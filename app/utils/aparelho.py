"""Descrição curta do aparelho a partir do User-Agent."""


def _sistema(ua: str) -> str:
    if "iPhone" in ua:
        return "iPhone"
    if "iPad" in ua:
        return "iPad"
    if "Android" in ua:
        return "Android"
    if "Windows" in ua:
        return "Windows"
    if "Mac OS X" in ua or "Macintosh" in ua:
        return "Mac"
    if "Linux" in ua:
        return "Linux"
    return "Aparelho"


def _navegador(ua: str) -> str:
    # a ordem importa: Edge e Chrome também dizem "Safari"
    for marca, nome in (("EdgA", "Edge"), ("Edg/", "Edge"), ("SamsungBrowser", "Samsung Internet"),
                        ("OPR/", "Opera"), ("Firefox", "Firefox"), ("FxiOS", "Firefox"),
                        ("CriOS", "Chrome"), ("Chrome", "Chrome"), ("Safari", "Safari")):
        if marca in ua:
            return nome
    return "Navegador"


def descrever(user_agent: str | None) -> str:
    """Ex.: 'iPhone · Safari'."""
    ua = user_agent or ""
    return f"{_sistema(ua)} · {_navegador(ua)}"
