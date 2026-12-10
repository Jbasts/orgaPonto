"""Dados da home do funcionário ("Meu dia", tela 04)."""
from datetime import timedelta
from typing import Any

from app.entities import Funcionario
from app.entities.enums import OrigemMarcacao, TipoMarcacao as T
from app.repositories.ajuste_repository import AjusteRepository
from app.services import dia_service, jornada_service
from app.services.jornada_service import ORDEM, proximo_tipo
from app.services.ponto_service import ROTULOS
from app.utils import datas

ROTULOS_CURTOS = {T.ENTRADA: "Entrada", T.SAIDA_ALMOCO: "Saída almoço",
                  T.VOLTA_ALMOCO: "Volta almoço", T.SAIDA: "Saída"}
DIAS_AVISO_AJUSTE = 7


def _hhmm(momento, tz: str) -> str:
    return datas.para_local(momento, tz).strftime("%H:%M")


def _linha_do_tempo(p, hoje, efetivas, proximo, tz: str) -> list[dict[str, Any]]:
    itens = []
    for tipo in ORDEM:
        m = efetivas.get(tipo)
        item: dict[str, Any] = {
            "tipo": tipo.value, "rotulo": ROTULOS_CURTOS[tipo],
            "previsto": p.previsto(tipo).strftime("%H:%M"),
            "estado": "feito" if m else "proximo" if tipo == proximo else "pendente",
            "horario": None, "automatica": False, "ajustada": False, "situacao": None,
        }
        if m:
            local = datas.para_local(m.horario, tz)
            texto, tom = jornada_service.situacao_marcacao(p, hoje, tipo, local.time())
            item.update({
                "horario": local.strftime("%H:%M"),
                "automatica": m.origem == OrigemMarcacao.LOGIN_AUTOMATICO.value,
                "ajustada": m.ajustada, "motivo_ajuste": m.motivo_ajuste,
                "situacao": {"texto": texto, "tom": tom},
            })
        itens.append(item)
    return itens


def _avisos(f: Funcionario, tz: str) -> list[dict[str, str]]:
    desde = datas.agora_utc() - timedelta(days=DIAS_AVISO_AJUSTE)
    avisos = []
    for a in AjusteRepository.ajustes_desde(f.id, desde):
        avisos.append({
            "tipo": "AJUSTE",
            "texto": (f"O administrador ajustou sua {ROTULOS_CURTOS[a.tipo].lower()} de "
                      f"{a.data_referencia:%d/%m} para {_hhmm(a.horario_novo, tz)}. Motivo: {a.motivo}."),
        })
    return avisos


def _trabalhando_agora(efetivas: dict) -> bool:
    """Entrou e não saiu, e não está no almoço."""
    no_almoco = T.SAIDA_ALMOCO in efetivas and T.VOLTA_ALMOCO not in efetivas
    return T.ENTRADA in efetivas and T.SAIDA not in efetivas and not no_almoco


def meu_dia(f: Funcionario, tz: str) -> dict[str, Any]:
    """Trabalhado hoje (ao vivo), banco de horas, próxima marcação e linha do tempo."""
    agora = datas.agora_utc()
    hoje = datas.data_referencia(agora, tz)
    p = dia_service.parametros_do(f)
    dia = dia_service.resumo_periodo(f, hoje, hoje, tz)[0]
    efetivas = dia.efetivas
    proximo = proximo_tipo(efetivas)
    em_andamento = dia_service.minutos_em_andamento(efetivas, agora)
    return {
        "data": hoje.isoformat(),
        "agora": datas.para_local(agora, tz).isoformat(),
        "dia_util": hoje.isoweekday() in p.dias_semana,
        "jornada": {
            "entrada": p.entrada.strftime("%H:%M"), "saida": p.saida.strftime("%H:%M"),
            "meta_minutos": jornada_service.duracao_jornada(p),
            "previsto_hoje_minutos": dia.resultado.previsto,
            "intervalo_min_minutos": p.intervalo_min_minutos,
        },
        "trabalhado_minutos": dia.resultado.trabalhado + em_andamento,
        "contando": _trabalhando_agora(efetivas),
        "banco_minutos": dia_service.banco_de_horas(f, tz),
        "proxima": {"tipo": proximo.value, "rotulo": ROTULOS[proximo]} if proximo else None,
        "linha_do_tempo": _linha_do_tempo(p, hoje, efetivas, proximo, tz),
        "ocorrencia": dia.ocorrencia.tipo.value if dia.ocorrencia else None,
        "avisos": _avisos(f, tz),
    }
