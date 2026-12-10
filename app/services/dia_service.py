"""Visão consolidada de dias: marcações efetivas (original + ajustes), resumo e banco de horas.

Usado pela home, histórico, espelho de ponto e backup.
"""
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta

from app.entities import Ajuste, Funcionario, Marcacao, Ocorrencia
from app.entities.enums import OrigemMarcacao, TipoMarcacao as T
from app.repositories.ajuste_repository import AjusteRepository
from app.repositories.jornada_repository import JornadaRepository
from app.repositories.marcacao_repository import MarcacaoRepository
from app.repositories.ocorrencia_repository import OcorrenciaRepository
from app.services import jornada_service
from app.services.jornada_service import ParametrosJornada, ResultadoDia
from app.utils import datas

# status do dia
OK, ATRASO, INCOMPLETO, FALTA, AJUSTADO, ABONADO, FOLGA, EM_ANDAMENTO = (
    "OK", "ATRASO", "INCOMPLETO", "FALTA", "AJUSTADO", "ABONADO", "FOLGA", "EM_ANDAMENTO",
)


@dataclass
class MarcacaoEfetiva:
    tipo: T
    horario: datetime  # UTC
    origem: str
    ajustada: bool = False
    marcacao_id: int | None = None
    motivo_ajuste: str | None = None
    observacao_ajuste: str | None = None


@dataclass
class DiaResumo:
    data: date
    efetivas: dict[T, MarcacaoEfetiva]
    resultado: ResultadoDia
    status: str
    ocorrencia: Ocorrencia | None = None
    avisos: list[str] = field(default_factory=list)

    @property
    def ajustado(self) -> bool:
        return any(m.ajustada for m in self.efetivas.values())


def combinar(marcacoes: Iterable[Marcacao], ajustes: Iterable[Ajuste]) -> dict[T, MarcacaoEfetiva]:
    """Original de cada tipo, substituída pelo ajuste mais recente (se houver)."""
    efetivas = {
        m.tipo: MarcacaoEfetiva(m.tipo, m.registrado_em, m.origem.value, False, m.id) for m in marcacoes
    }
    for a in sorted(ajustes, key=lambda a: (a.criado_em, a.id)):
        efetivas[a.tipo] = MarcacaoEfetiva(
            a.tipo, a.horario_novo, OrigemMarcacao.AJUSTE_ADMIN.value, True, a.marcacao_id,
            a.motivo, a.observacao,
        )
    return efetivas


def horarios_locais(efetivas: dict[T, MarcacaoEfetiva], tz: str) -> dict[T, time]:
    """Horário local (hora:minuto) de cada marcação, para os cálculos de jornada."""
    return {t: datas.para_local(m.horario, tz).time().replace(second=0, microsecond=0)
            for t, m in efetivas.items()}


def _ocorrencia_do_dia(ocorrencias: list[Ocorrencia], dia: date) -> Ocorrencia | None:
    # a do próprio funcionário tem prioridade sobre a geral (feriado)
    do_dia = [o for o in ocorrencias if o.data_inicio <= dia <= o.data_fim]
    do_dia.sort(key=lambda o: o.funcionario_id is None)
    return do_dia[0] if do_dia else None


def classificar(
    p: ParametrosJornada, dia: date, hoje: date, efetivas: dict[T, MarcacaoEfetiva],
    r: ResultadoDia, ocorrencia: Ocorrencia | None,
) -> str:
    """Status do dia para o histórico e o espelho."""
    abonado = ocorrencia is not None and ocorrencia.abona_horas
    if not efetivas:
        if abonado:
            return ABONADO
        if dia.isoweekday() not in p.dias_semana:
            return FOLGA
        return EM_ANDAMENTO if dia == hoje else FALTA
    if r.incompleto:
        return EM_ANDAMENTO if dia == hoje else INCOMPLETO
    if any(m.ajustada for m in efetivas.values()):
        return AJUSTADO
    if abonado:
        return ABONADO
    return ATRASO if r.atraso > 0 else OK


def parametros_do(f: Funcionario) -> ParametrosJornada:
    jornada = JornadaRepository.buscar_por_id(f.jornada_id) if f.jornada_id else None
    return jornada_service.parametros_de(jornada)


def resumo_periodo(f: Funcionario, inicio: date, fim: date, tz: str) -> list[DiaResumo]:
    """Um DiaResumo por dia do período (dias futuros ficam de fora)."""
    hoje = datas.data_referencia(datas.agora_utc(), tz)
    fim = min(fim, hoje)
    if fim < inicio:
        return []
    p = parametros_do(f)
    marcacoes = MarcacaoRepository.marcacoes_do_periodo(inicio, fim, f.id)
    ajustes = AjusteRepository.ajustes_do_periodo(inicio, fim, f.id)
    ocorrencias = OcorrenciaRepository.do_periodo(inicio, fim, f.id)

    dias: list[DiaResumo] = []
    dia = inicio
    while dia <= fim:
        efetivas = combinar(
            [m for m in marcacoes if m.data_referencia == dia],
            [a for a in ajustes if a.data_referencia == dia],
        )
        ocorrencia = _ocorrencia_do_dia(ocorrencias, dia)
        abonado = ocorrencia is not None and ocorrencia.abona_horas
        r = jornada_service.calcular_dia(p, dia, horarios_locais(efetivas, tz), abonado)
        if dia == hoje and r.incompleto:
            r.saldo = 0  # o dia ainda não acabou
        if dia == hoje and not efetivas:
            r.saldo = 0
        dias.append(DiaResumo(dia, efetivas, r, classificar(p, dia, hoje, efetivas, r, ocorrencia), ocorrencia))
        dia += timedelta(days=1)
    return dias


def banco_de_horas(f: Funcionario, tz: str, ate: date | None = None) -> int:
    """Saldo acumulado (minutos) desde a primeira marcação até ontem (ou até `ate`)."""
    inicio = MarcacaoRepository.primeira_data(f.id)
    if inicio is None:
        return 0
    hoje = datas.data_referencia(datas.agora_utc(), tz)
    fim = ate or hoje - timedelta(days=1)
    return jornada_service.banco_de_horas(d.resultado for d in resumo_periodo(f, inicio, fim, tz))


def efetivas_do_dia(funcionario_id: int, dia: date) -> dict[T, MarcacaoEfetiva]:
    return combinar(
        MarcacaoRepository.marcacoes_do_dia(funcionario_id, dia),
        AjusteRepository.ajustes_do_dia(funcionario_id, dia),
    )


def minutos_em_andamento(efetivas: dict[T, MarcacaoEfetiva], agora: datetime) -> int:
    """Minutos do período aberto agora (trabalhando desde a entrada ou desde a volta do almoço)."""
    if T.SAIDA in efetivas:
        return 0
    if T.VOLTA_ALMOCO in efetivas:
        inicio = efetivas[T.VOLTA_ALMOCO].horario
    elif T.ENTRADA in efetivas and T.SAIDA_ALMOCO not in efetivas:
        inicio = efetivas[T.ENTRADA].horario
    else:
        return 0
    return max(0, int((agora - inicio).total_seconds() // 60))
