"""Painel do dia do admin (tela 08): KPIs, marcações de hoje, mapa e alertas.

Tudo é calculado aqui, no servidor; o React só mostra.
"""
import csv
import io
import unicodedata
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Any

from app.entities import Funcionario, Justificativa, Local, Ocorrencia
from app.entities.enums import CategoriaJustificativa, Perfil, StatusJustificativa, TipoMarcacao as T
from app.repositories.ajuste_repository import AjusteRepository
from app.repositories.audit_log_repository import AuditLogRepository
from app.repositories.backup_repository import BackupRepository
from app.repositories.funcionario_repository import FuncionarioRepository
from app.repositories.jornada_repository import JornadaRepository
from app.repositories.justificativa_repository import JustificativaRepository
from app.repositories.local_repository import LocalRepository
from app.repositories.marcacao_repository import MarcacaoRepository
from app.repositories.ocorrencia_repository import OcorrenciaRepository
from app.services import auditoria_service, dia_service, eventos, geofence_service, jornada_service
from app.services.contexto import Contexto
from app.services.dia_service import MarcacaoEfetiva
from app.services.historico_service import ROTULO_OCORRENCIA
from app.services.jornada_service import ORDEM, ParametrosJornada
from app.utils import datas
from app.utils.geo import deslocamento_metros

# situação de cada funcionário agora
TRABALHANDO, ATRASO, ALMOCO, SAIU = "TRABALHANDO", "ATRASO", "ALMOCO", "SAIU"
AGUARDANDO, SEM_ENTRADA, EXTERNO = "AGUARDANDO", "SEM_ENTRADA", "EXTERNO"
OCORRENCIA, FOLGA = "OCORRENCIA", "FOLGA"
PRESENTES = (TRABALHANDO, ATRASO, ALMOCO)
FORA_DA_EQUIPE_HOJE = (OCORRENCIA, FOLGA)

ALERTA_SEM_ENTRADA_MIN = 15  # alerta "sem entrada" a partir de 08:15 (jornada das 08:00)
JANELA_VOLTA_ALMOCO_MIN = 10
MAX_ALERTAS_FORA_AREA = 5
PRAZO_BACKUP_DIA = 5  # sexta (ISO)
PRAZO_BACKUP_HORA = time(17, 0)


@dataclass(frozen=True)
class Situacao:
    codigo: str
    texto: str
    tom: str  # ok, info, warn, err, neutro
    atraso: int = 0
    icone: str | None = None


# ---------- regras puras ----------

def atraso_minutos(p: ParametrosJornada, dia: date, m: dict[T, time]) -> int:
    """Atraso já ocorrido (entrada e volta do almoço), respeitando a tolerância da CLT."""
    if dia.isoweekday() not in p.dias_semana:
        return 0
    contam = jornada_service.variacoes_que_contam(p, jornada_service.variacoes(p, m))
    return sum(-contam[t] for t in (T.ENTRADA, T.VOLTA_ALMOCO) if contam.get(t, 0) < 0)


def situacao_agora(
    p: ParametrosJornada, dia: date, agora: time, m: dict[T, time],
    ocorrencia: Ocorrencia | None = None, externo: bool = False,
) -> Situacao:
    """O que o funcionário está fazendo agora, a partir das marcações efetivas do dia."""
    if T.ENTRADA not in m:
        if ocorrencia is not None:
            return Situacao(OCORRENCIA, ROTULO_OCORRENCIA[ocorrencia.tipo], "neutro")
        if dia.isoweekday() not in p.dias_semana:
            return Situacao(FOLGA, "Folga", "neutro")
        if externo:
            return Situacao(EXTERNO, "Externo", "neutro", icone="pin")
        limite = _somar(p.entrada, p.tolerancia_marcacao_min)
        if agora <= limite:
            return Situacao(AGUARDANDO, "Aguardando", "neutro")
        return Situacao(SEM_ENTRADA, "Sem entrada", "err")
    atraso = atraso_minutos(p, dia, m)
    if T.SAIDA in m:
        return Situacao(SAIU, "Saiu", "neutro", atraso)
    if T.SAIDA_ALMOCO in m and T.VOLTA_ALMOCO not in m:
        return Situacao(ALMOCO, "Almoço", "info", atraso)
    if atraso:
        return Situacao(ATRASO, f"Atraso {atraso} min", "warn", atraso)
    return Situacao(TRABALHANDO, "Trabalhando", "ok")


def _somar(t: time, minutos: int) -> time:
    total = t.hour * 60 + t.minute + minutos
    return time(min(total // 60, 23), total % 60 if total < 24 * 60 else 59)


def alerta_backup(
    agora: datetime, ultimo: datetime | None, feito_semana: bool,
    feito_semana_anterior: bool, semana_anterior_tem_dados: bool,
) -> dict[str, Any]:
    """Backup da semana vence na sexta às 17:00. `agora` e `ultimo` no fuso da empresa."""
    hoje = agora.date()
    prazo = datetime.combine(hoje + timedelta(days=PRAZO_BACKUP_DIA - hoje.isoweekday()),
                             PRAZO_BACKUP_HORA, tzinfo=agora.tzinfo)
    if semana_anterior_tem_dados and not feito_semana_anterior:
        semana = datas.semana_iso(hoje - timedelta(days=7))
        return _alerta("backup", "err", "db",
                       ("Backup da semana passada ", False), (f"não foi gerado ({semana})", True), (".", False))
    if not feito_semana and agora >= prazo:
        return _alerta("backup", "err", "db",
                       ("Backup desta semana ", False), ("atrasado", True),
                       (f": o prazo era sexta, {prazo:%d/%m} às 17:00.", False))
    proximo = prazo if not feito_semana else prazo + timedelta(days=7)
    previsto = f". Próximo previsto: sexta, {proximo:%d/%m}."
    if ultimo is None:
        return _alerta("backup", "info", "db", ("Nenhum backup gerado ainda", True), (previsto, False))
    dias = (hoje - ultimo.date()).days
    quando = "hoje" if dias == 0 else "ontem" if dias == 1 else f"há {dias} dias"
    return _alerta("backup", "info", "db", ("Último backup ", False), (quando, True), (previsto, False))


def _alerta(tipo: str, tom: str, icone: str, *partes: tuple[str, bool]) -> dict[str, Any]:
    return {"tipo": tipo, "tom": tom, "icone": icone,
            "partes": [{"texto": t, "destaque": b} for t, b in partes]}


def _distancia(metros: float | None) -> str:
    if metros is None:
        return "?"
    if metros < 1000:
        return f"{round(metros)} m"
    return f"{metros / 1000:.1f} km".replace(".", ",")


def _sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")


def corresponde_busca(f: Funcionario, busca: str) -> bool:
    """Nome (sem acento, sem caixa) ou parte do CPF (a partir de 3 dígitos)."""
    busca = busca.strip()
    if not busca:
        return True
    digitos = "".join(c for c in busca if c.isdigit())
    if len(digitos) >= 3 and digitos in f.cpf:
        return True
    return _sem_acento(busca) in _sem_acento(f.nome)


# ---------- montagem do painel ----------

@dataclass
class _Linha:
    f: Funcionario
    p: ParametrosJornada
    efetivas: dict[T, MarcacaoEfetiva]
    situacao: Situacao
    ocorrencia: Ocorrencia | None


def _linhas(hoje: date, agora: datetime, tz: str) -> list[_Linha]:
    funcionarios = FuncionarioRepository.listar(apenas_ativos=True, perfil=Perfil.FUNCIONARIO)
    jornadas = {j.id: jornada_service.parametros_de(j) for j in JornadaRepository.listar()}
    marcacoes = MarcacaoRepository.marcacoes_do_periodo(hoje, hoje)
    ajustes = AjusteRepository.ajustes_do_periodo(hoje, hoje)
    ocorrencias = OcorrenciaRepository.do_periodo(hoje, hoje)
    externos = {j.funcionario_id for j in JustificativaRepository.listar_do_periodo(hoje, hoje)
                if _externo_valido(j)}
    hora = datas.para_local(agora, tz).time().replace(second=0, microsecond=0)

    linhas = []
    for f in funcionarios:
        p = jornadas.get(f.jornada_id) or jornada_service.parametros_de(None)
        efetivas = dia_service.combinar(
            [m for m in marcacoes if m.funcionario_id == f.id], [a for a in ajustes if a.funcionario_id == f.id]
        )
        ocorrencia = _ocorrencia_de(ocorrencias, f.id)
        situacao = situacao_agora(p, hoje, hora, dia_service.horarios_locais(efetivas, tz),
                                  ocorrencia, f.id in externos)
        linhas.append(_Linha(f, p, efetivas, situacao, ocorrencia))
    return linhas


def _externo_valido(j: Justificativa) -> bool:
    return j.categoria == CategoriaJustificativa.SERVICO_EXTERNO and j.status != StatusJustificativa.RECUSADA


def _ocorrencia_de(ocorrencias: list[Ocorrencia], funcionario_id: int) -> Ocorrencia | None:
    proprias = [o for o in ocorrencias if o.funcionario_id == funcionario_id]
    gerais = [o for o in ocorrencias if o.funcionario_id is None]
    return (proprias or gerais or [None])[0]


def _kpis(linhas: list[_Linha], agora: datetime) -> dict[str, Any]:
    equipe = [l for l in linhas if l.situacao.codigo not in FORA_DA_EQUIPE_HOJE]
    presentes = sum(1 for l in equipe if l.situacao.codigo in PRESENTES)
    no_almoco = [l for l in linhas if l.situacao.codigo == ALMOCO]
    limite = agora + timedelta(minutes=JANELA_VOLTA_ALMOCO_MIN)
    voltam = sum(
        1 for l in no_almoco
        if agora < l.efetivas[T.SAIDA_ALMOCO].horario + timedelta(minutes=l.p.intervalo_min_minutos) <= limite
    )
    atrasados = sum(1 for l in linhas if l.situacao.atraso > 0)
    sem_entrada = sum(1 for l in linhas if l.situacao.codigo == SEM_ENTRADA)
    limites = {_somar(l.p.entrada, l.p.tolerancia_marcacao_min) for l in linhas}

    if not no_almoco:
        almoco_txt = "ninguém no intervalo"
    elif voltam:
        almoco_txt = f"{voltam} {'volta' if voltam == 1 else 'voltam'} em {JANELA_VOLTA_ALMOCO_MIN} min"
    else:
        almoco_txt = "em intervalo"
    return {
        "presentes": presentes,
        "equipe": len(equipe),
        "percentual": round(100 * presentes / len(equipe)) if equipe else 0,
        "no_almoco": len(no_almoco),
        "no_almoco_texto": almoco_txt,
        "atrasos": atrasados,
        "atrasos_texto": f"após {next(iter(limites)):%H:%M}" if len(limites) == 1 else "além da tolerância",
        "sem_entrada": sem_entrada,
        "justificativas_pendentes": JustificativaRepository.contar_pendentes(),
    }


def _linha_json(l: _Linha, tz: str) -> dict[str, Any]:
    marcacoes = []
    for tipo in ORDEM:
        m = l.efetivas.get(tipo)
        marcacoes.append({
            "tipo": tipo.value,
            "horario": datas.para_local(m.horario, tz).strftime("%H:%M") if m else None,
            "ajustada": bool(m and m.ajustada),
        })
    obs = None
    if l.situacao.codigo == OCORRENCIA and l.ocorrencia:
        obs = l.ocorrencia.descricao or f"{ROTULO_OCORRENCIA[l.ocorrencia.tipo]} até {l.ocorrencia.data_fim:%d/%m}"
    s = l.situacao
    return {
        "funcionario_id": l.f.id, "nome": l.f.nome, "setor": l.f.setor,
        "marcacoes": marcacoes, "observacao": obs,
        "situacao": {"codigo": s.codigo, "texto": s.texto, "tom": s.tom, "icone": s.icone},
    }


def _local_principal(funcionarios: list[Funcionario]) -> Local | None:
    """O local da maioria da equipe (ou o primeiro ativo)."""
    contagem = Counter(f.local_id for f in funcionarios if f.local_id)
    for local_id, _ in contagem.most_common():
        local = LocalRepository.buscar_por_id(local_id)
        if local and local.ativo:
            return local
    ativos = LocalRepository.listar(apenas_ativos=True)
    return ativos[0] if ativos else None


def _inicio_fim_do_dia_utc(hoje: date, tz: str) -> tuple[datetime, datetime]:
    inicio = datetime.combine(hoje, time(0), tzinfo=datas.para_local(datas.agora_utc(), tz).tzinfo)
    return inicio, inicio + timedelta(days=1)


def _mapa(linhas: list[_Linha], hoje: date, tz: str, bloqueios: list) -> dict[str, Any]:
    local = _local_principal([l.f for l in linhas])
    if local is None:
        return {"local": None, "pontos": []}
    nomes = {l.f.id: l.f.nome for l in linhas}
    pontos = []
    for m in MarcacaoRepository.marcacoes_do_periodo(hoje, hoje):
        if m.funcionario_id in nomes and m.latitude is not None and m.longitude is not None:
            dx, dy = deslocamento_metros(local.latitude, local.longitude, m.latitude, m.longitude)
            pontos.append({"dx_m": round(dx, 1), "dy_m": round(dy, 1), "dentro": m.dentro_area,
                           "nome": nomes[m.funcionario_id], "tipo": m.tipo.value,
                           "horario": datas.para_local(m.registrado_em, tz).strftime("%H:%M")})
    for b in bloqueios:
        if b.funcionario_id in nomes and b.latitude is not None and b.longitude is not None:
            dx, dy = deslocamento_metros(local.latitude, local.longitude, b.latitude, b.longitude)
            pontos.append({"dx_m": round(dx, 1), "dy_m": round(dy, 1), "dentro": False,
                           "nome": nomes[b.funcionario_id], "tipo": "TENTATIVA",
                           "horario": datas.para_local(b.criado_em, tz).strftime("%H:%M")})
    return {"local": {"nome": local.nome, "raio_m": local.raio_metros}, "pontos": pontos}


def _alertas(linhas: list[_Linha], agora: datetime, hoje: date, tz: str, bloqueios: list) -> list[dict]:
    alertas = []
    hora = datas.para_local(agora, tz).time()
    for l in linhas:
        if l.situacao.codigo == SEM_ENTRADA and hora >= _somar(l.p.entrada, ALERTA_SEM_ENTRADA_MIN):
            alertas.append(_alerta("sem_entrada", "err", "alert", (l.f.nome, True),
                                   (f" não registrou entrada (prevista {l.p.entrada:%H:%M}).", False)))
    nomes = {l.f.id: l.f.nome for l in linhas}
    for b in bloqueios[:MAX_ALERTAS_FORA_AREA]:
        detalhe = b.detalhe or {}
        quem = nomes.get(b.funcionario_id, "Funcionário")
        quando = datas.para_local(b.criado_em, tz).strftime("%H:%M")
        motivo = detalhe.get("motivo")
        if motivo == geofence_service.PRECISAO_BAIXA:
            destaque, extra = "GPS impreciso", f"±{round(detalhe.get('precisao_m') or 0)} m"
        elif motivo == geofence_service.SEM_LOCAL:
            destaque, extra = "sem local cadastrado", ""
        else:
            destaque, extra = "fora da área", _distancia(detalhe.get("distancia_m"))
        alertas.append(_alerta("fora_area", "warn", "pin-off", ("Tentativa de marcação ", False),
                               (destaque, True), (f"{f' ({extra})' if extra else ''} · {quem} · {quando}", False)))
    if len(bloqueios) > MAX_ALERTAS_FORA_AREA:
        alertas.append(_alerta("fora_area", "warn", "pin-off",
                               (f"e mais {len(bloqueios) - MAX_ALERTAS_FORA_AREA} tentativas bloqueadas hoje.", False)))

    ini_ant, fim_ant = datas.inicio_fim_semana(*(hoje - timedelta(days=7)).isocalendar()[:2])
    recentes = BackupRepository.listar_recentes(1)
    alertas.append(alerta_backup(
        datas.para_local(agora, tz),
        datas.para_local(recentes[0].gerado_em, tz) if recentes else None,
        BackupRepository.buscar_por_semana(datas.semana_iso(hoje)) is not None,
        BackupRepository.buscar_por_semana(datas.semana_iso(ini_ant)) is not None,
        MarcacaoRepository.existe_no_periodo(ini_ant, fim_ant),
    ))
    return alertas


def _data_extenso(dia: date) -> str:
    return f"{datas.DIAS_LONGOS[dia.weekday()]}, {dia.day:02d} de {datas.MESES[dia.month - 1]} de {dia.year}"


def _filtrar(linhas: list[_Linha], setor: str | None, busca: str | None) -> list[_Linha]:
    return [l for l in linhas
            if (not setor or l.f.setor == setor) and corresponde_busca(l.f, busca or "")]


def resumo_dia(tz: str, setor: str | None = None, busca: str | None = None) -> dict[str, Any]:
    """Painel do dia. KPIs e alertas são da equipe toda; a tabela respeita setor e busca."""
    agora = datas.agora_utc()
    hoje = datas.data_referencia(agora, tz)
    linhas = _linhas(hoje, agora, tz)
    inicio, fim = _inicio_fim_do_dia_utc(hoje, tz)
    bloqueios, _ = AuditLogRepository.listar(
        inicio, fim, eventos=[eventos.MARCACAO_BLOQUEADA_FORA_AREA], por_pagina=200
    )
    return {
        "data": hoje.isoformat(),
        "data_extenso": _data_extenso(hoje),
        "atualizado_em": datas.para_local(agora, tz).strftime("%H:%M"),
        "kpis": _kpis(linhas, agora),
        "setores": sorted({l.f.setor for l in linhas if l.f.setor}),
        "linhas": [_linha_json(l, tz) for l in _filtrar(linhas, setor, busca)],
        "mapa": _mapa(linhas, hoje, tz, bloqueios),
        "alertas": _alertas(linhas, agora, hoje, tz, bloqueios),
    }


def contadores() -> dict[str, int]:
    """Números da sidebar (badge das justificativas)."""
    return {"justificativas_pendentes": JustificativaRepository.contar_pendentes()}


def exportar_csv(
    admin: Funcionario, tz: str, contexto: Contexto, setor: str | None = None, busca: str | None = None,
) -> tuple[str, bytes]:
    """CSV das marcações de hoje (separador ';' e BOM, para abrir direto no Excel). Grava no log."""
    agora = datas.agora_utc()
    hoje = datas.data_referencia(agora, tz)
    linhas = _filtrar(_linhas(hoje, agora, tz), setor, busca)
    saida = io.StringIO()
    w = csv.writer(saida, delimiter=";", lineterminator="\r\n")
    w.writerow(["Data", "Funcionário", "Setor", "Entrada", "Saída almoço", "Volta almoço", "Saída", "Situação"])
    for l in linhas:
        dados = _linha_json(l, tz)
        horarios = [(m["horario"] or "") + ("*" if m["ajustada"] else "") for m in dados["marcacoes"]]
        situacao = dados["observacao"] or dados["situacao"]["texto"]
        w.writerow([hoje.strftime("%d/%m/%Y"), l.f.nome, l.f.setor or "", *horarios, situacao])
    if any(m.ajustada for l in linhas for m in l.efetivas.values()):
        w.writerow([])
        w.writerow(["* horário ajustado pelo administrador"])
    auditoria_service.registrar(
        eventos.EXPORTACAO, contexto, funcionario_id=admin.id,
        detalhe={"relatorio": "marcacoes_do_dia", "data": hoje.isoformat(), "setor": setor,
                 "linhas": len(linhas)},
    )
    AuditLogRepository.confirmar()
    return f"orga-ponto_marcacoes_{hoje.isoformat()}.csv", ("﻿" + saida.getvalue()).encode("utf-8")
