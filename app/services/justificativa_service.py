"""Justificativas do funcionário (esquecimento, atestado, serviço externo...).

O funcionário nunca altera horário: a justificativa só sugere; quem decide é o admin.
"""
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from app.entities import Funcionario, Justificativa
from app.entities.enums import CategoriaJustificativa, StatusJustificativa, TipoMarcacao
from app.repositories.justificativa_repository import JustificativaRepository
from app.services import auditoria_service, eventos, ponto_service
from app.services.contexto import Contexto, Coordenadas
from app.utils import datas

DIAS_RETROATIVOS = 60
DESCRICAO_MIN, DESCRICAO_MAX = 10, 1000


@dataclass
class DadosJustificativa:
    data_referencia: date | None
    categoria: str
    descricao: str
    tipo_marcacao: str | None = None
    horario_sugerido: time | None = None


def validar(d: DadosJustificativa, agora_local: datetime) -> list[str]:
    """Regras puras do formulário."""
    erros: list[str] = []
    hoje = agora_local.date()
    if d.categoria not in CategoriaJustificativa.__members__:
        erros.append("Escolha o tipo da justificativa.")
    if d.data_referencia is None:
        erros.append("Informe o dia.")
    elif d.data_referencia > hoje:
        erros.append("Não é possível justificar um dia futuro.")
    elif d.data_referencia < hoje - timedelta(days=DIAS_RETROATIVOS):
        erros.append(f"Só é possível justificar os últimos {DIAS_RETROATIVOS} dias. Fale com o RH.")
    if d.tipo_marcacao and d.tipo_marcacao not in TipoMarcacao.__members__:
        erros.append("Marcação inválida.")
    if d.horario_sugerido and not d.tipo_marcacao:
        erros.append("Diga a qual marcação o horário se refere.")
    if (d.horario_sugerido and d.data_referencia == hoje
            and d.horario_sugerido > agora_local.time().replace(second=59, microsecond=0)):
        erros.append("O horário sugerido ainda não chegou.")
    tamanho = len((d.descricao or "").strip())
    if tamanho < DESCRICAO_MIN:
        erros.append(f"Descreva o que aconteceu (mínimo de {DESCRICAO_MIN} caracteres).")
    elif tamanho > DESCRICAO_MAX:
        erros.append(f"A descrição pode ter até {DESCRICAO_MAX} caracteres.")
    return erros


def criar(
    f: Funcionario, d: DadosJustificativa, contexto: Contexto, tz: str,
    coords: Coordenadas | None = None,
) -> tuple[Justificativa | None, list[str]]:
    """Valida e grava a justificativa como PENDENTE."""
    erros = validar(d, datas.para_local(datas.agora_utc(), tz))
    if erros:
        return None, erros
    tipo = TipoMarcacao[d.tipo_marcacao] if d.tipo_marcacao else None
    if JustificativaRepository.existe_pendente(f.id, d.data_referencia, tipo):
        return None, ["Já existe uma justificativa pendente para essa marcação nesse dia."]

    j = JustificativaRepository.adicionar(Justificativa(
        funcionario_id=f.id, data_referencia=d.data_referencia, tipo_marcacao=tipo,
        categoria=CategoriaJustificativa[d.categoria], horario_sugerido=d.horario_sugerido,
        descricao=d.descricao.strip(), status=StatusJustificativa.PENDENTE,
    ))
    auditoria_service.registrar(
        eventos.JUSTIFICATIVA_CRIADA, contexto, funcionario_id=f.id, coordenadas=coords,
        detalhe={"justificativa_id": j.id, "categoria": d.categoria, "data": d.data_referencia.isoformat(),
                 "tipo_marcacao": d.tipo_marcacao,
                 "precisao_m": coords.precisao if coords else None},
    )
    JustificativaRepository.confirmar()
    return j, []


def sugestao(f: Funcionario, tz: str) -> dict[str, str | None]:
    """Valores iniciais do formulário: hoje, próxima marcação e hora atual (servidor)."""
    agora = datas.para_local(datas.agora_utc(), tz)
    proximo = ponto_service.proxima_marcacao_do_dia(f.id, tz)
    return {
        "data": agora.date().isoformat(),
        "tipo_marcacao": proximo.value if proximo else None,
        "horario": agora.strftime("%H:%M"),
    }
