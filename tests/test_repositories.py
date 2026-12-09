from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from app.entities import Ajuste, AuditLog, Funcionario, Justificativa, Marcacao, Ocorrencia
from app.entities.enums import (
    CategoriaJustificativa, OrigemMarcacao, StatusJustificativa, TipoMarcacao as T, TipoOcorrencia,
)
from app.extensions import db
from app.repositories.ajuste_repository import AjusteRepository
from app.repositories.audit_log_repository import AuditLogRepository
from app.repositories.funcionario_repository import FuncionarioRepository
from app.repositories.justificativa_repository import JustificativaRepository
from app.repositories.marcacao_repository import MarcacaoRepository
from app.repositories.ocorrencia_repository import OcorrenciaRepository

DIA = date(2026, 12, 9)
UTC = timezone.utc


def nova_marcacao(f: Funcionario, tipo: T, hora: int, dia: date = DIA) -> Marcacao:
    return MarcacaoRepository.adicionar(Marcacao(
        funcionario_id=f.id, tipo=tipo, data_referencia=dia,
        registrado_em=datetime(dia.year, dia.month, dia.day, hora + 3, tzinfo=UTC),
        origem=OrigemMarcacao.MANUAL, hash_registro="0" * 64,
    ))


def test_funcionario_busca_por_cpf_e_email(funcionario: Funcionario) -> None:
    assert FuncionarioRepository.buscar_por_cpf("52998224725").id == funcionario.id
    assert FuncionarioRepository.buscar_por_email("MARIA@exemplo.com.br").id == funcionario.id
    assert FuncionarioRepository.buscar_por_cpf("00000000000") is None
    assert FuncionarioRepository.listar_setores() == ["Suporte"]


def test_marcacoes_do_dia_em_ordem(funcionario: Funcionario) -> None:
    nova_marcacao(funcionario, T.SAIDA_ALMOCO, 12)
    nova_marcacao(funcionario, T.ENTRADA, 8)
    nova_marcacao(funcionario, T.ENTRADA, 8, DIA - timedelta(days=1))
    tipos = [m.tipo for m in MarcacaoRepository.marcacoes_do_dia(funcionario.id, DIA)]
    assert tipos == [T.ENTRADA, T.SAIDA_ALMOCO]
    assert MarcacaoRepository.ultima_marcacao_do_dia(funcionario.id, DIA).tipo == T.SAIDA_ALMOCO
    assert MarcacaoRepository.existe(funcionario.id, DIA, T.ENTRADA)
    assert not MarcacaoRepository.existe(funcionario.id, DIA, T.SAIDA)
    assert len(MarcacaoRepository.marcacoes_do_periodo(DIA - timedelta(days=1), DIA)) == 3


def test_banco_impede_marcacao_repetida_no_dia(funcionario: Funcionario) -> None:
    nova_marcacao(funcionario, T.ENTRADA, 8)
    with pytest.raises(IntegrityError):
        nova_marcacao(funcionario, T.ENTRADA, 9)


def test_ajustes_do_dia(funcionario: Funcionario) -> None:
    AjusteRepository.adicionar(Ajuste(
        funcionario_id=funcionario.id, data_referencia=DIA, tipo=T.SAIDA,
        horario_novo=datetime(2026, 12, 9, 20, 40, tzinfo=UTC),
        motivo="ESQUECIMENTO", observacao="Esqueceu de marcar", admin_id=funcionario.id,
    ))
    assert len(AjusteRepository.ajustes_do_dia(funcionario.id, DIA)) == 1
    assert AjusteRepository.ajustes_do_dia(funcionario.id, DIA + timedelta(days=1)) == []


def test_justificativas_pendentes(funcionario: Funcionario) -> None:
    for status in (StatusJustificativa.PENDENTE, StatusJustificativa.APROVADA):
        JustificativaRepository.adicionar(Justificativa(
            funcionario_id=funcionario.id, data_referencia=DIA,
            categoria=CategoriaJustificativa.ESQUECIMENTO, descricao="x", status=status,
        ))
    assert JustificativaRepository.contar_pendentes() == 1
    assert len(JustificativaRepository.listar_do_funcionario(funcionario.id)) == 2


def test_ocorrencias_incluem_feriado_geral(funcionario: Funcionario) -> None:
    OcorrenciaRepository.adicionar(Ocorrencia(
        tipo=TipoOcorrencia.FERIADO, data_inicio=date(2026, 12, 25), data_fim=date(2026, 12, 25),
    ))
    OcorrenciaRepository.adicionar(Ocorrencia(
        funcionario_id=funcionario.id, tipo=TipoOcorrencia.FERIAS,
        data_inicio=date(2026, 12, 20), data_fim=date(2027, 1, 5),
    ))
    dezembro = OcorrenciaRepository.do_periodo(date(2026, 12, 1), date(2026, 12, 31), funcionario.id)
    assert [o.tipo for o in dezembro] == [TipoOcorrencia.FERIAS, TipoOcorrencia.FERIADO]
    assert OcorrenciaRepository.do_periodo(date(2026, 11, 1), date(2026, 11, 30)) == []


def test_audit_log_paginado_e_filtrado(funcionario: Funcionario) -> None:
    for evento in ["LOGIN_OK", "LOGIN_FALHA", "LOGIN_FALHA"]:
        AuditLogRepository.adicionar(AuditLog(funcionario_id=funcionario.id, evento=evento, detalhe={"a": 1}))
    db.session.commit()
    itens, total = AuditLogRepository.listar(eventos=["LOGIN_FALHA"], por_pagina=1)
    assert total == 2 and len(itens) == 1
    agora = datetime.now(UTC)
    contagem = AuditLogRepository.contar_por_evento(agora - timedelta(hours=1), agora + timedelta(hours=1))
    assert contagem == {"LOGIN_OK": 1, "LOGIN_FALHA": 2}
