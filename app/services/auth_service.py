"""Login por CPF e senha, bloqueio por tentativas e primeiro acesso."""
from dataclasses import dataclass
from datetime import timedelta

from app.entities import Funcionario
from app.repositories.funcionario_repository import FuncionarioRepository
from app.services import auditoria_service, eventos, senha_service
from app.services.cadastro_service import validar_senha
from app.services.contexto import Contexto
from app.utils import cpf as cpf_util
from app.utils import datas

MAX_TENTATIVAS = 5
BLOQUEIO = timedelta(minutes=15)
MSG_INVALIDO = "CPF ou senha incorretos."
_HASH_FALSO = senha_service.gerar_hash("senha-inexistente-para-igualar-tempo")

TROCAR_SENHA = "TROCAR_SENHA"
ACEITE_LGPD = "ACEITE_LGPD"


@dataclass
class ResultadoLogin:
    ok: bool
    funcionario: Funcionario | None = None
    mensagem: str | None = None
    codigo: str | None = None


def _falha(contexto: Contexto, cpf: str, motivo: str, f: Funcionario | None = None) -> None:
    auditoria_service.registrar(
        eventos.LOGIN_FALHA, contexto, funcionario_id=f.id if f else None,
        cpf_tentado=cpf[:11] or None, detalhe={"motivo": motivo},
    )


def _minutos_restantes(f: Funcionario) -> int:
    restante = f.bloqueado_ate - datas.agora_utc()
    return max(1, int(restante.total_seconds() // 60) + 1)


def autenticar(cpf: str, senha: str, contexto: Contexto) -> ResultadoLogin:
    """Confere CPF e senha. 5 erros seguidos bloqueiam a conta por 15 minutos."""
    cpf = cpf_util.limpar(cpf)
    f = FuncionarioRepository.buscar_por_cpf(cpf) if cpf_util.validar(cpf) else None
    if f is None:
        senha_service.verificar(_HASH_FALSO, senha or "")  # mesmo tempo de resposta
        _falha(contexto, cpf, "CPF_DESCONHECIDO")
        FuncionarioRepository.confirmar()
        return ResultadoLogin(False, mensagem=MSG_INVALIDO, codigo="INVALIDO")

    agora = datas.agora_utc()
    if f.bloqueado_ate and f.bloqueado_ate > agora:
        _falha(contexto, cpf, "CONTA_BLOQUEADA", f)
        FuncionarioRepository.confirmar()
        return ResultadoLogin(
            False, mensagem=f"Conta bloqueada por excesso de tentativas. Tente em {_minutos_restantes(f)} min.",
            codigo="BLOQUEADA",
        )

    if not senha_service.verificar(f.senha_hash, senha or ""):
        f.tentativas_login += 1
        if f.tentativas_login >= MAX_TENTATIVAS:
            f.bloqueado_ate, f.tentativas_login = agora + BLOQUEIO, 0
            auditoria_service.registrar(
                eventos.CONTA_BLOQUEADA, contexto, funcionario_id=f.id, cpf_tentado=cpf,
                detalhe={"minutos": int(BLOQUEIO.total_seconds() // 60)},
            )
            FuncionarioRepository.confirmar()
            return ResultadoLogin(
                False, mensagem="Muitas tentativas erradas. Conta bloqueada por 15 minutos.",
                codigo="BLOQUEADA",
            )
        _falha(contexto, cpf, "SENHA_ERRADA", f)
        FuncionarioRepository.confirmar()
        return ResultadoLogin(False, mensagem=MSG_INVALIDO, codigo="INVALIDO")

    if not f.ativo:
        _falha(contexto, cpf, "INATIVO", f)
        FuncionarioRepository.confirmar()
        return ResultadoLogin(False, mensagem="Acesso desativado. Fale com o RH.", codigo="INATIVO")

    f.tentativas_login, f.bloqueado_ate = 0, None
    auditoria_service.registrar(eventos.LOGIN_OK, contexto, funcionario_id=f.id)
    FuncionarioRepository.confirmar()
    return ResultadoLogin(True, funcionario=f)


def registrar_logout(funcionario_id: int, contexto: Contexto) -> None:
    auditoria_service.registrar(eventos.LOGOUT, contexto, funcionario_id=funcionario_id)
    FuncionarioRepository.confirmar()


def carregar_usuario(funcionario_id: str) -> Funcionario | None:
    """Usado pelo Flask-Login a cada requisição."""
    try:
        f = FuncionarioRepository.buscar_por_id(int(funcionario_id))
    except ValueError:
        return None
    return f if f and f.ativo else None


def pendencias_primeiro_acesso(f: Funcionario) -> list[str]:
    """O que falta antes de usar o sistema."""
    pendencias = []
    if f.trocar_senha:
        pendencias.append(TROCAR_SENHA)
    if f.aceite_lgpd_em is None:
        pendencias.append(ACEITE_LGPD)
    return pendencias


def concluir_primeiro_acesso(
    f: Funcionario, senha_atual: str, nova: str, confirmacao: str, aceite_lgpd: bool, contexto: Contexto
) -> list[str]:
    """Troca a senha e registra o aceite LGPD. Devolve erros (vazio = ok)."""
    pendencias = pendencias_primeiro_acesso(f)
    erros: list[str] = []
    if TROCAR_SENHA in pendencias:
        if not senha_service.verificar(f.senha_hash, senha_atual or ""):
            erros.append("A senha atual está incorreta.")
        erros += validar_senha(nova or "", confirmacao or "")
        if nova and nova == senha_atual:
            erros.append("A nova senha precisa ser diferente da atual.")
    if ACEITE_LGPD in pendencias and not aceite_lgpd:
        erros.append("É preciso aceitar o termo de uso da localização.")
    if erros:
        return erros

    if TROCAR_SENHA in pendencias:
        f.senha_hash, f.trocar_senha = senha_service.gerar_hash(nova), False
        auditoria_service.registrar(eventos.SENHA_ALTERADA, contexto, funcionario_id=f.id,
                                    detalhe={"motivo": "PRIMEIRO_ACESSO"})
    if ACEITE_LGPD in pendencias:
        f.aceite_lgpd_em = datas.agora_utc()
        auditoria_service.registrar(eventos.ACEITE_LGPD, contexto, funcionario_id=f.id)
    FuncionarioRepository.confirmar()
    return []
