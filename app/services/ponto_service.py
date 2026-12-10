"""Registro de marcações. O horário vem sempre do servidor."""
import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError

from app.entities import Funcionario, Marcacao
from app.entities.enums import OrigemMarcacao, TipoMarcacao as T
from app.repositories.local_repository import LocalRepository
from app.repositories.marcacao_repository import MarcacaoRepository
from app.services import auditoria_service, dia_service, eventos, geofence_service, jornada_service
from app.services.contexto import Contexto, Coordenadas
from app.services.geofence_service import ResultadoGeofence
from app.services.jornada_service import ORDEM, proximo_tipo  # noqa: F401  (reexportados)
from app.utils import datas
from app.utils.geo import haversine_metros

REGISTRADA = "REGISTRADA"
JA_EXISTIA = "JA_EXISTIA"
BLOQUEADA = "BLOQUEADA"
FORA_DE_ORDEM = "FORA_DE_ORDEM"

ROTULOS = {
    T.ENTRADA: "Entrada", T.SAIDA_ALMOCO: "Saída para o almoço",
    T.VOLTA_ALMOCO: "Volta do almoço", T.SAIDA: "Saída",
}


@dataclass
class ResultadoMarcacao:
    status: str
    tipo: T
    marcacao: Marcacao | None = None
    geofence: ResultadoGeofence | None = None
    situacao: tuple[str, str] | None = None  # (texto, tom)
    mensagem: str | None = None
    avisos: list[str] = field(default_factory=list)


def calcular_hash(funcionario_id: int, tipo: T, registrado_em: datetime, hash_anterior: str | None) -> str:
    """SHA-256 encadeado: cada marcação depende da anterior do mesmo funcionário."""
    base = "|".join([
        str(funcionario_id), tipo.value,
        registrado_em.astimezone(timezone.utc).isoformat(), hash_anterior or "",
    ])
    return hashlib.sha256(base.encode()).hexdigest()


def _hoje(tz: str):
    return datas.data_referencia(datas.agora_utc(), tz)


def proxima_marcacao_do_dia(funcionario_id: int, tz: str) -> T | None:
    return proximo_tipo(dia_service.efetivas_do_dia(funcionario_id, _hoje(tz)))


def intervalo_almoco_ate_agora(funcionario_id: int, tz: str) -> int | None:
    """Minutos desde a saída para o almoço (para a volta)."""
    efetivas = dia_service.efetivas_do_dia(funcionario_id, _hoje(tz))
    saida = efetivas.get(T.SAIDA_ALMOCO)
    if saida is None or T.VOLTA_ALMOCO in efetivas:
        return None
    return int((datas.agora_utc() - saida.horario).total_seconds() // 60)


def aviso_almoco(tipo: T, intervalo: int | None, minimo: int) -> str | None:
    """Almoço menor que o mínimo: avisa, mas não bloqueia."""
    if tipo != T.VOLTA_ALMOCO or intervalo is None or intervalo >= minimo:
        return None
    return (f"Seu intervalo foi de {jornada_service.formatar_minutos(intervalo)}. "
            f"O mínimo é {jornada_service.formatar_minutos(minimo)} (CLT, art. 71).")


def validar_ordem(feitas: set[T], tipo: T) -> str | None:
    """Mensagem de erro se o tipo pular ou repetir a ordem do dia."""
    if tipo in feitas:
        return f"{ROTULOS[tipo]} já foi registrada hoje."
    esperado = proximo_tipo(feitas)
    if esperado is None:
        return "Todas as marcações de hoje já foram feitas."
    if tipo != esperado:
        return f"A próxima marcação é: {ROTULOS[esperado]}."
    return None


def _gravar(
    funcionario: Funcionario, tipo: T, origem: OrigemMarcacao,
    coords: Coordenadas, geo: ResultadoGeofence, contexto: Contexto, tz: str,
) -> Marcacao:
    agora = datas.agora_utc()
    anterior = MarcacaoRepository.ultima_marcacao(funcionario.id)
    marcacao = MarcacaoRepository.adicionar(Marcacao(
        funcionario_id=funcionario.id, tipo=tipo, registrado_em=agora,
        data_referencia=datas.data_referencia(agora, tz),
        latitude=coords.latitude, longitude=coords.longitude, precisao_metros=coords.precisao,
        distancia_metros=round(geo.distancia_metros or 0, 1), dentro_area=True, externo=False,
        ip=contexto.ip, user_agent=(contexto.user_agent or "")[:400] or None, origem=origem,
        hash_registro=calcular_hash(funcionario.id, tipo, agora, anterior.hash_registro if anterior else None),
    ))
    auditoria_service.registrar(
        eventos.MARCACAO, contexto, funcionario_id=funcionario.id, coordenadas=coords,
        detalhe={"tipo": tipo.value, "origem": origem.value, "marcacao_id": marcacao.id,
                 "distancia_m": marcacao.distancia_metros},
    )
    return marcacao


def situacao(funcionario: Funcionario, marcacao: Marcacao, tz: str) -> tuple[str, str]:
    """Texto 'No horário', 'Atraso de 0h14' etc. para a tela."""
    local = datas.para_local(marcacao.registrado_em, tz)
    return jornada_service.situacao_marcacao(
        dia_service.parametros_do(funcionario), local.date(), marcacao.tipo, local.time()
    )


def _registrar(
    funcionario: Funcionario, tipo: T, origem: OrigemMarcacao, coords: Coordenadas | None,
    contexto: Contexto, tz: str, acao: str,
) -> ResultadoMarcacao:
    geo = geofence_service.validar_para_funcionario(funcionario, coords, contexto, acao)
    if not geo.permitido:
        MarcacaoRepository.confirmar()  # grava o bloqueio no log
        return ResultadoMarcacao(BLOQUEADA, tipo, geofence=geo, mensagem=geo.mensagem)
    intervalo = intervalo_almoco_ate_agora(funcionario.id, tz)
    try:
        marcacao = _gravar(funcionario, tipo, origem, coords, geo, contexto, tz)
        MarcacaoRepository.confirmar()
    except IntegrityError:  # duplo toque / dois aparelhos ao mesmo tempo
        MarcacaoRepository.desfazer()
        return ResultadoMarcacao(JA_EXISTIA, tipo, mensagem=f"{ROTULOS[tipo]} já foi registrada.")
    minimo = dia_service.parametros_do(funcionario).intervalo_min_minutos
    avisos = [a for a in [aviso_almoco(tipo, intervalo, minimo)] if a]
    return ResultadoMarcacao(REGISTRADA, tipo, marcacao, geo, situacao(funcionario, marcacao, tz), avisos=avisos)


def registrar_entrada_automatica(
    funcionario: Funcionario, coords: Coordenadas | None, contexto: Contexto, tz: str
) -> ResultadoMarcacao:
    """Cria a ENTRADA no login, só se ainda não houver entrada no dia."""
    if T.ENTRADA in dia_service.efetivas_do_dia(funcionario.id, _hoje(tz)):
        return ResultadoMarcacao(JA_EXISTIA, T.ENTRADA)
    return _registrar(funcionario, T.ENTRADA, OrigemMarcacao.LOGIN_AUTOMATICO, coords, contexto, tz,
                      "ENTRADA_AUTOMATICA")


def registrar_marcacao(
    funcionario: Funcionario, tipo: T, coords: Coordenadas | None, contexto: Contexto, tz: str
) -> ResultadoMarcacao:
    """Marcação manual (com confirmação na tela): respeita a ordem e a cerca virtual."""
    feitas = set(dia_service.efetivas_do_dia(funcionario.id, _hoje(tz)))
    erro_ordem = validar_ordem(feitas, tipo)
    if erro_ordem:
        status = JA_EXISTIA if tipo in feitas else FORA_DE_ORDEM
        return ResultadoMarcacao(status, tipo, mensagem=erro_ordem)
    return _registrar(funcionario, tipo, OrigemMarcacao.MANUAL, coords, contexto, tz, f"MARCAR_{tipo.value}")


@dataclass
class Previa:
    tipo: T | None
    horario: str
    geofence: ResultadoGeofence
    dx_m: float | None = None  # posição do celular em relação ao centro do local (metros, leste +)
    dy_m: float | None = None  # (metros, norte +)
    intervalo: int | None = None
    aviso: str | None = None


def previa(funcionario: Funcionario, coords: Coordenadas | None, tz: str) -> Previa:
    """O que a folha de confirmação mostra antes de marcar (não grava nada)."""
    local = LocalRepository.buscar_por_id(funcionario.local_id) if funcionario.local_id else None
    geo = geofence_service.avaliar(local, coords)
    tipo = proxima_marcacao_do_dia(funcionario.id, tz)
    intervalo = intervalo_almoco_ate_agora(funcionario.id, tz) if tipo == T.VOLTA_ALMOCO else None
    minimo = dia_service.parametros_do(funcionario).intervalo_min_minutos
    dx = dy = None
    if local and coords:
        dy = haversine_metros(local.latitude, local.longitude, coords.latitude, local.longitude)
        dx = haversine_metros(local.latitude, local.longitude, local.latitude, coords.longitude)
        dy = dy if coords.latitude >= local.latitude else -dy
        dx = dx if coords.longitude >= local.longitude else -dx
    return Previa(
        tipo, datas.para_local(datas.agora_utc(), tz).strftime("%H:%M"), geo,
        dx, dy, intervalo, aviso_almoco(tipo, intervalo, minimo) if tipo else None,
    )
