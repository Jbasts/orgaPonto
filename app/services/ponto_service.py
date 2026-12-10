"""Registro de marcações. O horário vem sempre do servidor."""
import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError

from app.entities import Funcionario, Marcacao
from app.entities.enums import OrigemMarcacao, TipoMarcacao
from app.repositories.jornada_repository import JornadaRepository
from app.repositories.marcacao_repository import MarcacaoRepository
from app.services import auditoria_service, eventos, geofence_service, jornada_service
from app.services.contexto import Contexto, Coordenadas
from app.services.geofence_service import ResultadoGeofence
from app.utils import datas

REGISTRADA = "REGISTRADA"
JA_EXISTIA = "JA_EXISTIA"
BLOQUEADA = "BLOQUEADA"


@dataclass
class ResultadoMarcacao:
    status: str
    tipo: TipoMarcacao
    marcacao: Marcacao | None = None
    geofence: ResultadoGeofence | None = None
    situacao: tuple[str, str] | None = None  # (texto, tom)


ORDEM = (TipoMarcacao.ENTRADA, TipoMarcacao.SAIDA_ALMOCO, TipoMarcacao.VOLTA_ALMOCO, TipoMarcacao.SAIDA)


def proximo_tipo(feitas: set[TipoMarcacao]) -> TipoMarcacao | None:
    """Próxima marcação na ordem do dia; None se o dia já está completo."""
    for tipo in ORDEM:
        if tipo not in feitas:
            return tipo
    return None


def proxima_marcacao_do_dia(funcionario_id: int, tz: str) -> TipoMarcacao | None:
    hoje = datas.data_referencia(datas.agora_utc(), tz)
    return proximo_tipo({m.tipo for m in MarcacaoRepository.marcacoes_do_dia(funcionario_id, hoje)})


def calcular_hash(
    funcionario_id: int, tipo: TipoMarcacao, registrado_em: datetime, hash_anterior: str | None
) -> str:
    """SHA-256 encadeado: cada marcação depende da anterior do mesmo funcionário."""
    base = "|".join([
        str(funcionario_id), tipo.value,
        registrado_em.astimezone(timezone.utc).isoformat(), hash_anterior or "",
    ])
    return hashlib.sha256(base.encode()).hexdigest()


def _gravar(
    funcionario: Funcionario, tipo: TipoMarcacao, origem: OrigemMarcacao,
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
        hash_registro=calcular_hash(
            funcionario.id, tipo, agora, anterior.hash_registro if anterior else None
        ),
    ))
    auditoria_service.registrar(
        eventos.MARCACAO, contexto, funcionario_id=funcionario.id, coordenadas=coords,
        detalhe={"tipo": tipo.value, "origem": origem.value, "marcacao_id": marcacao.id,
                 "distancia_m": marcacao.distancia_metros},
    )
    return marcacao


def situacao(funcionario: Funcionario, marcacao: Marcacao, tz: str) -> tuple[str, str]:
    """Texto 'No horário', 'Atraso de 0h14' etc. para a tela."""
    jornada = JornadaRepository.buscar_por_id(funcionario.jornada_id) if funcionario.jornada_id else None
    local = datas.para_local(marcacao.registrado_em, tz)
    return jornada_service.situacao_marcacao(
        jornada_service.parametros_de(jornada), local.date(), marcacao.tipo, local.time()
    )


def registrar_entrada_automatica(
    funcionario: Funcionario, coords: Coordenadas | None, contexto: Contexto, tz: str
) -> ResultadoMarcacao:
    """Cria a ENTRADA no login, só se ainda não houver entrada no dia."""
    tipo = TipoMarcacao.ENTRADA
    hoje = datas.data_referencia(datas.agora_utc(), tz)
    if MarcacaoRepository.existe(funcionario.id, hoje, tipo):
        return ResultadoMarcacao(JA_EXISTIA, tipo)

    geo = geofence_service.validar_para_funcionario(funcionario, coords, contexto, "ENTRADA_AUTOMATICA")
    if not geo.permitido:
        MarcacaoRepository.confirmar()  # grava o bloqueio no log
        return ResultadoMarcacao(BLOQUEADA, tipo, geofence=geo)

    try:
        marcacao = _gravar(funcionario, tipo, OrigemMarcacao.LOGIN_AUTOMATICO, coords, geo, contexto, tz)
        MarcacaoRepository.confirmar()
    except IntegrityError:  # dois logins ao mesmo tempo: o outro já gravou
        MarcacaoRepository.desfazer()
        return ResultadoMarcacao(JA_EXISTIA, tipo)
    return ResultadoMarcacao(REGISTRADA, tipo, marcacao, geo, situacao(funcionario, marcacao, tz))
