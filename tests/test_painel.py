from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from flask.testing import FlaskClient
from sqlalchemy import select

from app.entities import AuditLog, Backup, Funcionario, Justificativa, Ocorrencia
from app.entities.enums import (
    CategoriaJustificativa, Perfil, StatusJustificativa, TipoMarcacao as T, TipoOcorrencia,
)
from app.extensions import db
from app.services import painel_service as ps
from app.services.jornada_service import ParametrosJornada
from tests.conftest import SENHA, criar_funcionario
from tests.test_ponto import QUARTA, Relogio, criar_dia, em, relogio  # noqa: F401

TZ = ZoneInfo("America/Sao_Paulo")
P = ParametrosJornada()
ADMIN_CPF = "39053344705"


def _cpf(base: str) -> str:
    """Completa 9 dígitos com os verificadores."""
    for peso in (10, 11):
        soma = sum(int(d) * (peso - i) for i, d in enumerate(base))
        base += str(0 if soma * 10 % 11 == 10 else soma * 10 % 11)
    return base


def _pessoa(nome: str, setor: str, n: int) -> Funcionario:
    f = criar_funcionario(cpf=_cpf(f"{n:09d}"), email=f"p{n}@exemplo.com.br")
    f.nome, f.setor = nome, setor
    db.session.commit()
    return f


def _logar_admin(client: FlaskClient) -> None:
    criar_funcionario(cpf=ADMIN_CPF, perfil=Perfil.ADMIN, email="admin@exemplo.com.br")
    assert client.post("/api/login", json={"cpf": ADMIN_CPF, "senha": SENHA}).status_code == 200


def _horas(**kw: tuple[int, int]) -> dict[T, time]:
    return {T[k]: time(*v) for k, v in kw.items()}


# ---------- regras puras ----------

def test_situacao_antes_e_depois_da_tolerancia() -> None:
    assert ps.situacao_agora(P, QUARTA, time(8, 5), {}).codigo == ps.AGUARDANDO
    assert ps.situacao_agora(P, QUARTA, time(8, 6), {}).codigo == ps.SEM_ENTRADA
    assert ps.situacao_agora(P, QUARTA, time(9, 0), {}, externo=True).codigo == ps.EXTERNO
    assert ps.situacao_agora(P, date(2026, 12, 12), time(9, 0), {}).codigo == ps.FOLGA  # sábado


def test_situacao_com_marcacoes() -> None:
    s = ps.situacao_agora(P, QUARTA, time(9, 0), _horas(ENTRADA=(8, 5)))
    assert s.codigo == ps.TRABALHANDO and s.atraso == 0  # dentro da tolerância
    s = ps.situacao_agora(P, QUARTA, time(9, 0), _horas(ENTRADA=(8, 22)))
    assert (s.codigo, s.texto, s.tom) == (ps.ATRASO, "Atraso 22 min", "warn")
    s = ps.situacao_agora(P, QUARTA, time(12, 10), _horas(ENTRADA=(8, 16), SAIDA_ALMOCO=(12, 10)))
    assert s.codigo == ps.ALMOCO and s.atraso == 16  # almoço tem prioridade, mas o atraso conta
    s = ps.situacao_agora(P, QUARTA, time(18, 0), _horas(
        ENTRADA=(8, 0), SAIDA_ALMOCO=(12, 0), VOLTA_ALMOCO=(13, 0), SAIDA=(17, 40)))
    assert s.codigo == ps.SAIU


def test_atraso_respeita_limite_diario_da_clt() -> None:
    # 4 + 7 = 11 min > 10 no dia: as duas variações contam
    assert ps.atraso_minutos(P, QUARTA, _horas(ENTRADA=(8, 4), SAIDA_ALMOCO=(12, 0), VOLTA_ALMOCO=(13, 7))) == 11
    # 4 + 4 = 8 min: tolerado
    assert ps.atraso_minutos(P, QUARTA, _horas(ENTRADA=(8, 4), SAIDA_ALMOCO=(12, 0), VOLTA_ALMOCO=(13, 4))) == 0
    assert ps.atraso_minutos(P, date(2026, 12, 12), _horas(ENTRADA=(9, 0))) == 0  # sábado


def _texto(alerta: dict) -> str:
    return "".join(p["texto"] for p in alerta["partes"])


def test_alerta_backup() -> None:
    quarta = datetime(2026, 12, 9, 10, 0, tzinfo=TZ)
    sexta_18h = datetime(2026, 12, 11, 18, 0, tzinfo=TZ)
    a = ps.alerta_backup(quarta, None, False, False, False)
    assert a["tom"] == "info" and _texto(a) == "Nenhum backup gerado ainda. Próximo previsto: sexta, 11/12."
    a = ps.alerta_backup(quarta, datetime(2026, 12, 3, 9, 0, tzinfo=TZ), False, True, True)
    assert a["tom"] == "info" and "há 6 dias" in _texto(a)
    a = ps.alerta_backup(sexta_18h, None, False, True, True)
    assert a["tom"] == "err" and "atrasado" in _texto(a)
    a = ps.alerta_backup(sexta_18h, sexta_18h, True, True, True)
    assert a["tom"] == "info" and "hoje" in _texto(a) and "18/12" in _texto(a)
    a = ps.alerta_backup(quarta, None, False, False, True)  # semana passada teve ponto e ficou sem backup
    assert a["tom"] == "err" and "2026-W49" in _texto(a)


def test_busca_por_nome_sem_acento_ou_cpf() -> None:
    f = Funcionario(nome="Júlia Conceição", cpf="52998224725")
    assert ps.corresponde_busca(f, "julia conc")
    assert ps.corresponde_busca(f, "982.247")
    assert not ps.corresponde_busca(f, "carlos")
    assert ps.corresponde_busca(f, "  ")


# ---------- endpoints ----------

def test_painel_exige_admin(client: FlaskClient, funcionario: Funcionario, relogio: Relogio) -> None:
    assert client.get("/api/admin/resumo-dia").status_code == 401
    client.post("/api/login", json={"cpf": funcionario.cpf, "senha": SENHA})
    for url in ("/api/admin/resumo-dia", "/api/admin/resumo-dia.csv", "/api/admin/contadores"):
        r = client.get(url)
        assert r.status_code == 403 and r.get_json()["erro"] == "SEM_PERMISSAO"


def _equipe(maria: Funcionario) -> dict[str, Funcionario]:
    maria.setor = "Suporte TI"
    rafael = _pessoa("Rafael Moreira", "Impressão", 101)
    juliana = _pessoa("Juliana Souza", "Comercial", 102)
    carlos = _pessoa("Carlos Ferreira", "Suporte TI", 103)
    larissa = _pessoa("Larissa Costa", "Impressão", 104)
    marcos = _pessoa("Marcos Teixeira", "Hiper", 105)
    inativo = _pessoa("Ex Funcionário", "Hiper", 106)
    inativo.ativo = False
    criar_dia(maria, QUARTA, {T.ENTRADA: (7, 57)})
    criar_dia(rafael, QUARTA, {T.ENTRADA: (8, 16), T.SAIDA_ALMOCO: (9, 35)})
    criar_dia(juliana, QUARTA, {T.ENTRADA: (8, 22)})
    db.session.add(Ocorrencia(funcionario_id=larissa.id, tipo=TipoOcorrencia.FERIAS,
                              data_inicio=date(2026, 12, 1), data_fim=date(2026, 12, 19)))
    db.session.add(Justificativa(
        funcionario_id=marcos.id, data_referencia=QUARTA, categoria=CategoriaJustificativa.SERVICO_EXTERNO,
        descricao="Cliente no centro.", status=StatusJustificativa.PENDENTE,
    ))
    db.session.add(AuditLog(
        evento="MARCACAO_BLOQUEADA_FORA_AREA", funcionario_id=rafael.id, criado_em=em(8, 12),
        detalhe={"motivo": "FORA_DO_RAIO", "distancia_m": 2400}, latitude=-22.5, longitude=-43.15,
    ))
    db.session.commit()
    return {"rafael": rafael, "carlos": carlos}


def test_resumo_do_dia(client: FlaskClient, funcionario: Funcionario, relogio: Relogio) -> None:
    _equipe(funcionario)
    relogio.agora = em(10, 30)
    _logar_admin(client)
    r = client.get("/api/admin/resumo-dia")
    assert r.status_code == 200
    d = r.get_json()
    assert d["data_extenso"] == "Quarta, 09 de dezembro de 2026"

    k = d["kpis"]
    assert (k["presentes"], k["equipe"], k["percentual"]) == (3, 5, 60)  # Larissa de férias fica de fora
    assert (k["no_almoco"], k["no_almoco_texto"]) == (1, "1 volta em 10 min")  # saiu 09:35, volta 10:35
    assert (k["atrasos"], k["atrasos_texto"]) == (2, "após 08:05")
    assert k["sem_entrada"] == 1 and k["justificativas_pendentes"] == 1

    situacoes = {l["nome"]: l["situacao"]["texto"] for l in d["linhas"]}
    assert situacoes == {
        "Maria da Silva": "Trabalhando", "Rafael Moreira": "Almoço", "Juliana Souza": "Atraso 22 min",
        "Carlos Ferreira": "Sem entrada", "Larissa Costa": "Férias", "Marcos Teixeira": "Externo",
    }  # admin e inativo não aparecem
    larissa = next(l for l in d["linhas"] if l["nome"] == "Larissa Costa")
    assert larissa["observacao"] == "Férias até 19/12"
    assert d["setores"] == ["Comercial", "Hiper", "Impressão", "Suporte TI"]

    textos = [_texto(a) for a in d["alertas"]]
    assert "Carlos Ferreira não registrou entrada (prevista 08:00)." in textos
    assert "Tentativa de marcação fora da área (2,4 km) · Rafael Moreira · 08:12" in textos
    assert textos[-1].startswith("Nenhum backup gerado ainda")

    assert d["mapa"]["local"] == {"nome": "Sede", "raio_m": 150}
    tentativas = [p for p in d["mapa"]["pontos"] if p["tipo"] == "TENTATIVA"]
    assert len(tentativas) == 1 and not tentativas[0]["dentro"]


def test_filtro_por_setor_e_busca_so_afetam_a_tabela(
    client: FlaskClient, funcionario: Funcionario, relogio: Relogio,
) -> None:
    _equipe(funcionario)
    relogio.agora = em(10, 30)
    _logar_admin(client)
    d = client.get("/api/admin/resumo-dia?setor=Impressão").get_json()
    assert {l["nome"] for l in d["linhas"]} == {"Rafael Moreira", "Larissa Costa"}
    assert d["kpis"]["equipe"] == 5
    d = client.get("/api/admin/resumo-dia?busca=julia").get_json()
    assert [l["nome"] for l in d["linhas"]] == ["Juliana Souza"]


def test_alerta_sem_entrada_so_depois_das_0815(
    client: FlaskClient, funcionario: Funcionario, relogio: Relogio,
) -> None:
    relogio.agora = em(8, 10)
    _logar_admin(client)
    d = client.get("/api/admin/resumo-dia").get_json()
    assert d["kpis"]["sem_entrada"] == 1
    assert not [a for a in d["alertas"] if a["tipo"] == "sem_entrada"]
    relogio.agora = em(8, 15)
    d = client.get("/api/admin/resumo-dia").get_json()
    assert [a for a in d["alertas"] if a["tipo"] == "sem_entrada"]


def test_backup_da_semana_aparece_no_alerta(
    client: FlaskClient, funcionario: Funcionario, relogio: Relogio,
) -> None:
    relogio.agora = em(10, 0)
    db.session.add(Backup(semana_iso="2026-W50", periodo_inicio=date(2026, 12, 7), periodo_fim=date(2026, 12, 13),
                          gerado_em=em(9, 0, date(2026, 12, 8)), qtd_registros=10, sha256="0" * 64,
                          nome_arquivo="orga-ponto_2026-S50.zip"))
    db.session.commit()
    _logar_admin(client)
    backup = client.get("/api/admin/resumo-dia").get_json()["alertas"][-1]
    assert backup["tom"] == "info"
    assert _texto(backup) == "Último backup ontem. Próximo previsto: sexta, 18/12."


def test_exportar_csv(client: FlaskClient, funcionario: Funcionario, relogio: Relogio) -> None:
    _equipe(funcionario)
    relogio.agora = em(10, 30)
    _logar_admin(client)
    r = client.get("/api/admin/resumo-dia.csv?setor=Impressão")
    assert r.status_code == 200 and r.mimetype == "text/csv"
    assert 'filename="orga-ponto_marcacoes_2026-12-09.csv"' in r.headers["Content-Disposition"]
    texto = r.data.decode("utf-8")
    assert texto.startswith("﻿Data;Funcionário;Setor;Entrada")
    assert "09/12/2026;Rafael Moreira;Impressão;08:16;09:35;;;Almoço" in texto
    assert "Larissa Costa;Impressão;;;;;Férias até 19/12" in texto
    assert "Maria" not in texto
    log = db.session.scalar(select(AuditLog).where(AuditLog.evento == "EXPORTACAO"))
    assert log is not None and log.detalhe["linhas"] == 2 and log.detalhe["setor"] == "Impressão"


def test_contadores(client: FlaskClient, funcionario: Funcionario, relogio: Relogio) -> None:
    db.session.add(Justificativa(
        funcionario_id=funcionario.id, data_referencia=QUARTA, categoria=CategoriaJustificativa.OUTRO,
        descricao="Teste.", status=StatusJustificativa.PENDENTE,
    ))
    db.session.commit()
    _logar_admin(client)
    assert client.get("/api/admin/contadores").get_json() == {"justificativas_pendentes": 1}
