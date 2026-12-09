"""Cálculos de jornada (funções puras, sem banco).

Tolerância CLT art. 58 §1º: variações de até 5 min por marcação, limitadas a 10 min
no dia, não contam. Se o total do dia passar de 10 min, todas as variações contam
(Súmula 366 TST). Uma marcação acima de 5 min sempre conta.
"""
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date, time

from app.entities.enums import TipoMarcacao as T

ORDEM: tuple[T, ...] = (T.ENTRADA, T.SAIDA_ALMOCO, T.VOLTA_ALMOCO, T.SAIDA)
LIMITE_SEM_INTERVALO_MIN = 6 * 60  # CLT art. 71: acima de 6h exige intervalo


@dataclass(frozen=True)
class ParametrosJornada:
    entrada: time = time(8, 0)
    saida_almoco: time = time(12, 0)
    volta_almoco: time = time(13, 0)
    saida: time = time(17, 40)
    intervalo_min_minutos: int = 60
    dias_semana: frozenset[int] = frozenset({1, 2, 3, 4, 5})  # ISO: 1 = segunda
    tolerancia_marcacao_min: int = 5
    tolerancia_dia_min: int = 10

    def previsto(self, tipo: T) -> time:
        return {T.ENTRADA: self.entrada, T.SAIDA_ALMOCO: self.saida_almoco,
                T.VOLTA_ALMOCO: self.volta_almoco, T.SAIDA: self.saida}[tipo]


@dataclass
class ResultadoDia:
    previsto: int
    trabalhado: int
    saldo: int
    atraso: int
    intervalo: int | None
    intervalo_insuficiente: bool
    dentro_tolerancia: bool
    faltando: list[T] = field(default_factory=list)

    @property
    def incompleto(self) -> bool:
        return bool(self.faltando) and len(self.faltando) < len(ORDEM)


def _min(t: time) -> int:
    return t.hour * 60 + t.minute


def minutos_previstos(p: ParametrosJornada, dia: date, abonado: bool = False) -> int:
    """Minutos a cumprir no dia (0 em folga, fim de semana ou dia abonado)."""
    if abonado or dia.isoweekday() not in p.dias_semana:
        return 0
    almoco = _min(p.volta_almoco) - _min(p.saida_almoco)
    return _min(p.saida) - _min(p.entrada) - almoco


def minutos_trabalhados(m: Mapping[T, time]) -> int:
    """Soma dos períodos completos (entrada→saída do almoço, volta→saída)."""
    if T.SAIDA_ALMOCO not in m and T.VOLTA_ALMOCO not in m:
        pares = [(T.ENTRADA, T.SAIDA)]
    else:
        pares = [(T.ENTRADA, T.SAIDA_ALMOCO), (T.VOLTA_ALMOCO, T.SAIDA)]
    return sum(max(0, _min(m[b]) - _min(m[a])) for a, b in pares if a in m and b in m)


def minutos_intervalo(m: Mapping[T, time]) -> int | None:
    """Duração do almoço, ou None se faltar uma das marcações."""
    if T.SAIDA_ALMOCO in m and T.VOLTA_ALMOCO in m:
        return _min(m[T.VOLTA_ALMOCO]) - _min(m[T.SAIDA_ALMOCO])
    return None


def variacoes(p: ParametrosJornada, m: Mapping[T, time]) -> dict[T, int]:
    """Variação de cada marcação em minutos; positivo = trabalhou a mais."""
    sinal = {T.ENTRADA: -1, T.SAIDA_ALMOCO: 1, T.VOLTA_ALMOCO: -1, T.SAIDA: 1}
    return {t: sinal[t] * (_min(m[t]) - _min(p.previsto(t))) for t in ORDEM if t in m}


def _variacoes_que_contam(p: ParametrosJornada, v: dict[T, int]) -> dict[T, int]:
    if sum(abs(x) for x in v.values()) > p.tolerancia_dia_min:
        return v
    return {t: x for t, x in v.items() if abs(x) > p.tolerancia_marcacao_min}


def calcular_dia(
    p: ParametrosJornada, dia: date, m: Mapping[T, time], abonado: bool = False
) -> ResultadoDia:
    """Trabalhado, previsto, saldo, atraso, intervalo e tolerância de um dia."""
    previsto = minutos_previstos(p, dia, abonado)
    trabalhado = minutos_trabalhados(m)
    intervalo = minutos_intervalo(m)
    faltando = [t for t in ORDEM if t not in m]
    completo = not faltando

    if completo and previsto:
        contam = _variacoes_que_contam(p, variacoes(p, m))
        saldo = sum(contam.values())
        atraso = sum(-contam.get(t, 0) for t in (T.ENTRADA, T.VOLTA_ALMOCO) if contam.get(t, 0) < 0)
        dentro = not contam
    else:
        saldo, atraso, dentro = trabalhado - previsto, 0, False

    if intervalo is not None:
        insuficiente = intervalo < p.intervalo_min_minutos
    else:
        insuficiente = T.ENTRADA in m and T.SAIDA in m and trabalhado > LIMITE_SEM_INTERVALO_MIN

    return ResultadoDia(previsto, trabalhado, saldo, atraso, intervalo, insuficiente, dentro, faltando)


def banco_de_horas(resultados: Iterable[ResultadoDia]) -> int:
    """Saldo acumulado (minutos) de um período."""
    return sum(r.saldo for r in resultados)


def formatar_minutos(minutos: int) -> str:
    """520 → '8h40'; -14 → '-0h14'."""
    sinal = "-" if minutos < 0 else ""
    h, mi = divmod(abs(minutos), 60)
    return f"{sinal}{h}h{mi:02d}"
