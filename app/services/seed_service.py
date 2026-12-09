"""Carga inicial: jornada padrão, local da sede e admin."""
from datetime import date, datetime, time, timezone

from app.entities import Funcionario, Jornada, Local
from app.entities.enums import Perfil
from app.repositories.funcionario_repository import FuncionarioRepository
from app.repositories.jornada_repository import JornadaRepository
from app.repositories.local_repository import LocalRepository
from app.services import senha_service
from app.services.cadastro_service import DadosCadastro, validar_cadastro
from app.utils import cpf as cpf_util

NOME_JORNADA = "Padrão 08:00-17:40"
NOME_LOCAL = "Sede Petrópolis"
ENDERECO_SEDE = "Rua Teresa, 156 - Lj 20 - Centro, Petrópolis - RJ, 25625-018"
# Aproximado (trecho da Rua Teresa no Centro, OpenStreetMap). Refinar na loja pela
# tela de locais ("Usar minha localização atual") antes de liberar o ponto.
LAT_SEDE, LNG_SEDE = -22.5148, -43.1753


class SeedErro(Exception):
    pass


def _jornada_padrao() -> Jornada:
    existente = JornadaRepository.buscar_por_nome(NOME_JORNADA)
    if existente:
        return existente
    return JornadaRepository.adicionar(Jornada(
        nome=NOME_JORNADA, entrada=time(8, 0), saida_almoco=time(12, 0),
        volta_almoco=time(13, 0), saida=time(17, 40), intervalo_min_minutos=60,
        dias_semana="1,2,3,4,5", tolerancia_marcacao_min=5, tolerancia_dia_min=10,
    ))


def _local_sede() -> Local:
    existente = LocalRepository.buscar_por_nome(NOME_LOCAL)
    if existente:
        return existente
    return LocalRepository.adicionar(Local(
        nome=NOME_LOCAL, endereco=ENDERECO_SEDE, latitude=LAT_SEDE, longitude=LNG_SEDE,
        raio_metros=150, precisao_maxima_metros=100, ativo=True,
    ))


def _ler_nascimento(valor: str) -> date | None:
    try:
        return date.fromisoformat(valor.strip())
    except ValueError:
        return None


def executar_seed(env: dict[str, str]) -> list[str]:
    """Cria (se faltar) jornada, local e admin. Devolve mensagens do que foi feito."""
    msgs: list[str] = []
    jornada = _jornada_padrao()
    local = _local_sede()

    cpf = cpf_util.limpar(env.get("ADMIN_CPF"))
    if FuncionarioRepository.buscar_por_cpf(cpf):
        FuncionarioRepository.confirmar()
        return ["Jornada e local OK. Admin já existia, nada alterado."]

    senha = env.get("ADMIN_SENHA", "")
    email = env.get("ADMIN_EMAIL", "").strip()
    dados = DadosCadastro(
        nome=env.get("ADMIN_NOME", ""), cpf=cpf,
        data_nascimento=_ler_nascimento(env.get("ADMIN_NASCIMENTO", "")),
        email=email, email_confirmacao=email, senha=senha, senha_confirmacao=senha,
    )
    erros = validar_cadastro(dados, date.today())
    if erros:
        FuncionarioRepository.desfazer()
        raise SeedErro("Corrija o .env (ADMIN_*): " + " ".join(erros))

    FuncionarioRepository.adicionar(Funcionario(
        nome=dados.nome.strip(), cpf=cpf, data_nascimento=dados.data_nascimento,
        email=dados.email.lower(), email_confirmado_em=datetime.now(timezone.utc),
        senha_hash=senha_service.gerar_hash(senha), perfil=Perfil.ADMIN, ativo=True,
        jornada_id=jornada.id, local_id=local.id, trocar_senha=True,
    ))
    FuncionarioRepository.confirmar()
    msgs.append(f"Admin {cpf_util.mascarar(cpf)} criado (trocar senha no 1º acesso).")
    return msgs
