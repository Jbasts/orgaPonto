"""Anexos das justificativas (foto ou PDF, até 5 MB).

Ficam em UPLOAD_DIR, fora de qualquer pasta pública, com nome aleatório.
O tipo é conferido pelo conteúdo (assinatura do arquivo), não pela extensão.
"""
import uuid
from pathlib import Path

from flask import current_app

TAMANHO_MAX = 5 * 1024 * 1024
MIMETYPES = {"jpg": "image/jpeg", "png": "image/png", "webp": "image/webp", "pdf": "application/pdf"}
PASTA = "justificativas"


def detectar_tipo(conteudo: bytes) -> str | None:
    """Extensão pelo conteúdo: jpg, png, webp ou pdf; None se não for aceito."""
    if conteudo.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if conteudo.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if conteudo[:4] == b"RIFF" and conteudo[8:12] == b"WEBP":
        return "webp"
    if conteudo.startswith(b"%PDF-"):
        return "pdf"
    return None


def validar(conteudo: bytes) -> tuple[str | None, str | None]:
    """(extensão, erro). Exatamente um dos dois vem preenchido."""
    if not conteudo:
        return None, "O arquivo anexado está vazio."
    if len(conteudo) > TAMANHO_MAX:
        return None, "O anexo pode ter até 5 MB."
    ext = detectar_tipo(conteudo)
    if ext is None:
        return None, "Anexe uma foto (JPG, PNG ou WEBP) ou um PDF."
    return ext, None


def _base() -> Path:
    return Path(current_app.config["UPLOAD_DIR"]).resolve()


def salvar(conteudo: bytes, ext: str) -> str:
    """Grava o arquivo e devolve o caminho relativo guardado no banco."""
    relativo = f"{PASTA}/{uuid.uuid4().hex}.{ext}"
    destino = _base() / relativo
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(conteudo)
    return relativo


def caminho_absoluto(relativo: str | None) -> Path | None:
    """Caminho no disco, só se estiver dentro de UPLOAD_DIR e existir."""
    if not relativo:
        return None
    base = _base()
    caminho = (base / relativo).resolve()
    if not caminho.is_relative_to(base) or not caminho.is_file():
        return None
    return caminho


def remover(relativo: str | None) -> None:
    caminho = caminho_absoluto(relativo)
    if caminho:
        caminho.unlink(missing_ok=True)


def mimetype(relativo: str) -> str:
    return MIMETYPES.get(relativo.rsplit(".", 1)[-1], "application/octet-stream")
