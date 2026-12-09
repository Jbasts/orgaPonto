"""Envio de e-mail e confirmação de endereço por link."""
import smtplib
from email.message import EmailMessage

from flask import current_app
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.entities import Funcionario
from app.repositories.funcionario_repository import FuncionarioRepository
from app.services import auditoria_service, eventos
from app.services.contexto import Contexto
from app.utils import datas

VALIDADE_LINK_S = 48 * 3600
_SALT = "confirmar-email"

# Em testes (MAIL_SUPRIMIR=True) os e-mails ficam aqui em vez de sair.
caixa_saida: list[EmailMessage] = []


def _serializador() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt=_SALT)


def enviar(destinatario: str, assunto: str, texto: str) -> None:
    """Envia um e-mail de texto pelo SMTP configurado no .env."""
    cfg = current_app.config
    msg = EmailMessage()
    msg["From"] = cfg["MAIL_REMETENTE"] or cfg["MAIL_USUARIO"]
    msg["To"] = destinatario
    msg["Subject"] = assunto
    msg.set_content(texto)
    if cfg.get("MAIL_SUPRIMIR"):
        caixa_saida.append(msg)
        return
    with smtplib.SMTP(cfg["MAIL_SERVIDOR"], cfg["MAIL_PORTA"], timeout=20) as smtp:
        smtp.starttls()
        smtp.login(cfg["MAIL_USUARIO"], cfg["MAIL_SENHA"])
        smtp.send_message(msg)


def gerar_token(f: Funcionario) -> str:
    return _serializador().dumps({"id": f.id, "email": f.email.lower()})


def enviar_confirmacao(f: Funcionario, contexto: Contexto) -> bool:
    """Manda o link de confirmação. Devolve False se o envio falhar."""
    link = f"{current_app.config['URL_BASE'].rstrip('/')}/confirmar-email?token={gerar_token(f)}"
    texto = (
        f"Olá, {f.nome.split()[0]}!\n\n"
        "Confirme seu e-mail no Orga Ponto abrindo o link abaixo (válido por 48 horas):\n\n"
        f"{link}\n\nSe não foi você, ignore esta mensagem.\n\nOrga Tecnologia"
    )
    try:
        enviar(f.email, "Orga Ponto: confirme seu e-mail", texto)
    except (smtplib.SMTPException, OSError) as erro:
        current_app.logger.warning("Falha ao enviar e-mail de confirmação: %s", erro)
        return False
    auditoria_service.registrar(eventos.EMAIL_CONFIRMACAO_ENVIADA, contexto, funcionario_id=f.id)
    FuncionarioRepository.confirmar()
    return True


def confirmar(token: str, contexto: Contexto) -> str | None:
    """Confirma o e-mail do token. Devolve mensagem de erro ou None se deu certo."""
    try:
        dados = _serializador().loads(token, max_age=VALIDADE_LINK_S)
    except SignatureExpired:
        return "Este link expirou. Peça um novo no seu perfil."
    except BadSignature:
        return "Link inválido."
    f = FuncionarioRepository.buscar_por_id(int(dados.get("id", 0)))
    if f is None or f.email.lower() != dados.get("email"):
        return "Link inválido: o e-mail foi alterado depois do envio."
    if f.email_confirmado_em is None:
        f.email_confirmado_em = datas.agora_utc()
        auditoria_service.registrar(eventos.EMAIL_CONFIRMADO, contexto, funcionario_id=f.id)
        FuncionarioRepository.confirmar()
    return None
