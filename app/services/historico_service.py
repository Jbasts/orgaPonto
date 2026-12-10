"""Histórico do funcionário (tela 06): semana, mês ou período, com status por dia.

Usa o mesmo cálculo do dia (dia_service) da home, do espelho e do backup.
"""
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from app.entities import Funcionario, Justificativa
from app.entities.enums import TipoMarcacao as T, TipoOcorrencia
from app.repositories.justificativa_repository import JustificativaRepository
from app.repositories.marcacao_repository import MarcacaoRepository
from app.services import dia_service
from app.services.dia_service import DiaResumo
from app.services.jornada_service import ORDEM
from app.utils import datas

SEMANA, MES, PERIODO = "semana", "mes", "periodo"
MAX_DIAS_PERIODO = 93

ROTULO_STATUS = {
    dia_service.OK: ("OK", "ok"),
    dia_service.ATRASO: ("Atraso", "warn"),
    dia_service.INCOMPLETO: ("Incompleto", "err"),
    dia_service.FALTA: ("Falta", "err"),
    dia_service.AJUSTADO: ("Ajustado", "info"),
    dia_service.ABONADO: ("Abonado", "neutro"),
    dia_service.FOLGA: ("Folga", "neutro"),
    dia_service.EM_ANDAMENTO: ("Em andamento", "info"),
}
FALTA_DE = {T.ENTRADA: "Falta entrada", T.SAIDA_ALMOCO: "Falta almoço",
            T.VOLTA_ALMOCO: "Falta volta", T.SAIDA: "Falta saída"}
ROTULO_OCORRENCIA = {TipoOcorrencia.FERIAS: "Férias", TipoOcorrencia.ATESTADO: "Atestado médico",
                     TipoOcorrencia.FOLGA: "Folga", TipoOcorrencia.FERIADO: "Feriado"}


class PeriodoInvalido(ValueError):
    pass


@dataclass(frozen=True)
class Periodo:
    modo: str
    inicio: date
    fim: date
    titulo: str
    anterior: date | None = None  # referência para navegar
    proximo: date | None = None


def calcular_periodo(modo: str, hoje: date, ref: date | None = None,
                     inicio: date | None = None, fim: date | None = None) -> Periodo:
    """Datas do filtro. Semana = segunda a domingo; mês = mês inteiro; período = livre."""
    ref = min(ref or hoje, hoje)
    if modo == SEMANA:
        seg = ref - timedelta(days=ref.weekday())
        dom = seg + timedelta(days=6)
        prox = seg + timedelta(days=7)
        return Periodo(SEMANA, seg, dom, datas.titulo_intervalo(seg, dom),
                       seg - timedelta(days=7), prox if prox <= hoje else None)
    if modo == MES:
        primeiro = ref.replace(day=1)
        seguinte = (primeiro + timedelta(days=32)).replace(day=1)
        anterior = (primeiro - timedelta(days=1)).replace(day=1)
        return Periodo(MES, primeiro, seguinte - timedelta(days=1), datas.titulo_mes(primeiro),
                       anterior, seguinte if seguinte <= hoje else None)
    if modo == PERIODO:
        if inicio is None or fim is None:
            raise PeriodoInvalido("Informe o início e o fim do período.")
        if fim < inicio:
            raise PeriodoInvalido("O fim do período é antes do início.")
        if inicio > hoje:
            raise PeriodoInvalido("O período ainda não começou.")
        fim = min(fim, hoje)
        if (fim - inicio).days + 1 > MAX_DIAS_PERIODO:
            raise PeriodoInvalido(f"Escolha um período de até {MAX_DIAS_PERIODO} dias.")
        return Periodo(PERIODO, inicio, fim, datas.titulo_intervalo(inicio, fim))
    raise PeriodoInvalido("Filtro inválido.")


def rotulo_status(d: DiaResumo) -> tuple[str, str]:
    """Texto e tom da pílula do dia (ex.: 'Falta saída', 'err')."""
    if d.status == dia_service.INCOMPLETO and len(d.resultado.faltando) == 1:
        return FALTA_DE[d.resultado.faltando[0]], "err"
    return ROTULO_STATUS[d.status]


def _inicio_do_funcionario(f: Funcionario, tz: str) -> date:
    """Não mostra falta antes do cadastro (nem antes da primeira marcação, se for anterior)."""
    cadastro = datas.data_referencia(f.criado_em, tz) if f.criado_em else date.min
    primeira = MarcacaoRepository.primeira_data(f.id)
    return min(cadastro, primeira) if primeira else cadastro


def _dia_json(d: DiaResumo, justificativas: list[Justificativa], tz: str) -> dict[str, Any]:
    texto, tom = rotulo_status(d)
    marcacoes = []
    for tipo in ORDEM:
        m = d.efetivas.get(tipo)
        marcacoes.append({
            "tipo": tipo.value,
            "horario": datas.para_local(m.horario, tz).strftime("%H:%M") if m else None,
            "ajustada": bool(m and m.ajustada),
            "motivo_ajuste": m.motivo_ajuste if m else None,
            "observacao_ajuste": m.observacao_ajuste if m else None,
        })
    ocorrencia = None
    if d.ocorrencia:
        ocorrencia = d.ocorrencia.descricao or ROTULO_OCORRENCIA[d.ocorrencia.tipo]
    return {
        "data": d.data.isoformat(),
        "dia_semana": datas.DIAS_CURTOS[d.data.weekday()],
        "dia": f"{d.data.day:02d}",
        "status": d.status, "status_rotulo": texto, "status_tom": tom,
        "marcacoes": marcacoes,
        "faltando": [t.value for t in d.resultado.faltando] if d.efetivas else [],
        "trabalhado_minutos": d.resultado.trabalhado,
        "previsto_minutos": d.resultado.previsto,
        "saldo_minutos": d.resultado.saldo,
        "ocorrencia": ocorrencia,
        "justificativas": [{"id": j.id, "status": j.status.value} for j in justificativas],
    }


def _mostrar(d: DiaResumo) -> bool:
    # fim de semana/folga sem marcação não aparece na lista
    return not (d.status == dia_service.FOLGA and not d.efetivas)


def historico(f: Funcionario, periodo: Periodo, tz: str) -> dict[str, Any]:
    """Dias do período (sem os futuros) e totais de dias encerrados."""
    inicio = max(periodo.inicio, _inicio_do_funcionario(f, tz))
    dias = [d for d in dia_service.resumo_periodo(f, inicio, periodo.fim, tz) if _mostrar(d)]
    justs = JustificativaRepository.listar_do_funcionario_periodo(f.id, periodo.inicio, periodo.fim)

    encerrados = [d for d in dias if d.status != dia_service.EM_ANDAMENTO]
    trabalhado = sum(d.resultado.trabalhado for d in encerrados)
    previsto = sum(d.resultado.previsto for d in encerrados)
    saldo = sum(d.resultado.saldo for d in encerrados)
    titulo = periodo.titulo
    if dias and periodo.modo != MES:
        titulo = datas.titulo_intervalo(dias[0].data, dias[-1].data)
    return {
        "inicio": periodo.inicio.isoformat(), "fim": periodo.fim.isoformat(), "titulo": titulo,
        "anterior": periodo.anterior.isoformat() if periodo.anterior else None,
        "proximo": periodo.proximo.isoformat() if periodo.proximo else None,
        "totais": {"trabalhado_minutos": trabalhado, "previsto_minutos": previsto, "saldo_minutos": saldo},
        "dias": [_dia_json(d, [j for j in justs if j.data_referencia == d.data], tz) for d in dias],
    }


def resumo_do_dia(f: Funcionario, dia: date, tz: str) -> DiaResumo | None:
    """Resumo de um único dia (None se for futuro)."""
    dias = dia_service.resumo_periodo(f, dia, dia, tz)
    return dias[0] if dias else None
