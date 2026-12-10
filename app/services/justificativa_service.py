"""Justificativas do funcionário (esquecimento, atestado, serviço externo...).

O funcionário nunca altera horário: a justificativa só sugere; quem decide é o admin.
"""
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Any

from app.entities import Funcionario, Justificativa
from app.entities.enums import CategoriaJustificativa, StatusJustificativa, TipoMarcacao
from app.repositories.justificativa_repository import JustificativaRepository
from app.services import anexo_service, auditoria_service, dia_service, eventos, historico_service, ponto_service
from app.services.contexto import Contexto, Coordenadas
from app.utils import datas

DIAS_RETROATIVOS = 60
DESCRICAO_MIN, DESCRICAO_MAX = 10, 1000

ROTULO_CATEGORIA = {
    CategoriaJustificativa.ESQUECIMENTO: "Esqueci de marcar",
    CategoriaJustificativa.ATESTADO: "Atestado médico",
    CategoriaJustificativa.SERVICO_EXTERNO: "Serviço externo",
    CategoriaJustificativa.PROBLEMA_APP: "Problema no app",
    CategoriaJustificativa.ATRASO: "Atraso",
    CategoriaJustificativa.OUTRO: "Outro",
}
ROTULO_STATUS = {StatusJustificativa.PENDENTE: "Pendente", StatusJustificativa.APROVADA: "Aprovada",
                 StatusJustificativa.RECUSADA: "Recusada"}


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
    coords: Coordenadas | None = None, anexo: bytes | None = None,
) -> tuple[Justificativa | None, list[str]]:
    """Valida e grava a justificativa como PENDENTE (com o anexo opcional)."""
    erros = validar(d, datas.para_local(datas.agora_utc(), tz))
    ext = None
    if anexo is not None:
        ext, erro_anexo = anexo_service.validar(anexo)
        if erro_anexo:
            erros.append(erro_anexo)
    if erros:
        return None, erros
    tipo = TipoMarcacao[d.tipo_marcacao] if d.tipo_marcacao else None
    if JustificativaRepository.existe_pendente(f.id, d.data_referencia, tipo):
        return None, ["Já existe uma justificativa pendente para essa marcação nesse dia."]

    caminho = anexo_service.salvar(anexo, ext) if anexo is not None and ext else None
    try:
        j = JustificativaRepository.adicionar(Justificativa(
            funcionario_id=f.id, data_referencia=d.data_referencia, tipo_marcacao=tipo,
            categoria=CategoriaJustificativa[d.categoria], horario_sugerido=d.horario_sugerido,
            descricao=d.descricao.strip(), status=StatusJustificativa.PENDENTE, anexo_caminho=caminho,
        ))
        auditoria_service.registrar(
            eventos.JUSTIFICATIVA_CRIADA, contexto, funcionario_id=f.id, coordenadas=coords,
            detalhe={"justificativa_id": j.id, "categoria": d.categoria,
                     "data": d.data_referencia.isoformat(), "tipo_marcacao": d.tipo_marcacao,
                     "anexo": caminho is not None,
                     "precisao_m": coords.precisao if coords else None},
        )
        JustificativaRepository.confirmar()
    except Exception:
        JustificativaRepository.desfazer()
        anexo_service.remover(caminho)
        raise
    return j, []


def para_json(j: Justificativa, tz: str) -> dict[str, Any]:
    """Justificativa como o funcionário (e o admin) vê."""
    return {
        "id": j.id,
        "data_referencia": j.data_referencia.isoformat(),
        "dia_semana": datas.DIAS_LONGOS[j.data_referencia.weekday()],
        "categoria": j.categoria.value, "categoria_rotulo": ROTULO_CATEGORIA[j.categoria],
        "tipo_marcacao": j.tipo_marcacao.value if j.tipo_marcacao else None,
        "tipo_rotulo": ponto_service.ROTULOS[j.tipo_marcacao] if j.tipo_marcacao else "Dia inteiro",
        "horario_sugerido": j.horario_sugerido.strftime("%H:%M") if j.horario_sugerido else None,
        "descricao": j.descricao,
        "status": j.status.value, "status_rotulo": ROTULO_STATUS[j.status],
        "resposta_admin": j.resposta_admin,
        "analisado_em": datas.para_local(j.analisado_em, tz).strftime("%d/%m/%Y %H:%M") if j.analisado_em else None,
        "criado_em": datas.para_local(j.criado_em, tz).strftime("%d/%m/%Y %H:%M") if j.criado_em else None,
        "anexo": anexo_service.mimetype(j.anexo_caminho).split("/")[0] if j.anexo_caminho else None,
    }


def minhas(f: Funcionario, tz: str) -> list[dict[str, Any]]:
    """Justificativas do funcionário, mais recentes primeiro."""
    return [para_json(j, tz) for j in JustificativaRepository.listar_do_funcionario(f.id)]


def anexo_de(usuario: Funcionario, justificativa_id: int) -> tuple[Path, str] | None:
    """Arquivo do anexo, só para o dono da justificativa ou o admin."""
    j = JustificativaRepository.buscar_por_id(justificativa_id)
    if j is None or not (usuario.is_admin or j.funcionario_id == usuario.id):
        return None
    caminho = anexo_service.caminho_absoluto(j.anexo_caminho)
    if caminho is None:
        return None
    return caminho, anexo_service.mimetype(j.anexo_caminho)


def sugestao(f: Funcionario, tz: str, dia: date | None = None) -> dict[str, Any]:
    """Valores iniciais do formulário e situação do dia escolhido.

    Hoje: próxima marcação e hora atual do servidor. Dia passado: a primeira
    marcação que falta e o horário previsto dela.
    """
    agora = datas.para_local(datas.agora_utc(), tz)
    hoje = agora.date()
    dia = dia or hoje
    resposta: dict[str, Any] = {
        "hoje": hoje.isoformat(), "data": dia.isoformat(),
        "data_minima": (hoje - timedelta(days=DIAS_RETROATIVOS)).isoformat(),
        "dia_semana": datas.DIAS_LONGOS[dia.weekday()],
        "tipo_marcacao": None, "horario": None, "status": None, "status_rotulo": None, "status_tom": None,
    }
    if dia > hoje or dia < hoje - timedelta(days=DIAS_RETROATIVOS):
        return resposta
    resumo = historico_service.resumo_do_dia(f, dia, tz)
    if resumo is not None:
        texto, tom = historico_service.rotulo_status(resumo)
        resposta.update({"status": resumo.status, "status_rotulo": texto, "status_tom": tom})
    if dia == hoje:
        proximo = ponto_service.proxima_marcacao_do_dia(f.id, tz)
        resposta.update({"tipo_marcacao": proximo.value if proximo else None,
                         "horario": agora.strftime("%H:%M")})
    elif resumo is not None and resumo.efetivas and resumo.resultado.faltando:
        falta = resumo.resultado.faltando[0]
        p = dia_service.parametros_do(f)
        resposta.update({"tipo_marcacao": falta.value, "horario": p.previsto(falta).strftime("%H:%M")})
    return resposta
