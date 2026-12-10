"""Conversão de entidades e resultados para JSON."""
from typing import Any

from app.entities import Funcionario
from app.services import auth_service
from app.services.ponto_service import ResultadoMarcacao
from app.utils import aparelho, datas


def usuario(f: Funcionario) -> dict[str, Any]:
    return {
        "id": f.id,
        "nome": f.nome,
        "primeiro_nome": f.nome.split()[0],
        "perfil": f.perfil.value,
        "email": f.email,
        "email_confirmado": f.email_confirmado_em is not None,
        "pendencias": auth_service.pendencias_primeiro_acesso(f),
    }


def _saudacao(hora: int) -> str:
    return "Bom dia" if 5 <= hora < 12 else "Boa tarde" if hora < 18 else "Boa noite"


def marcacao(res: ResultadoMarcacao | None, user_agent: str | None, tz: str) -> dict[str, Any] | None:
    if res is None:
        return None
    dados: dict[str, Any] = {
        "status": res.status, "tipo": res.tipo.value, "mensagem": res.mensagem, "avisos": res.avisos,
    }
    if res.marcacao:
        local = datas.para_local(res.marcacao.registrado_em, tz)
        texto, tom = res.situacao or ("", "ok")
        dados.update({
            "horario": local.strftime("%H:%M"),
            "saudacao": _saudacao(local.hour),
            "distancia_m": round(res.marcacao.distancia_metros or 0),
            "aparelho": aparelho.descrever(user_agent),
            "situacao": {"texto": texto, "tom": tom},
        })
    geo = res.geofence
    if geo:
        dados["local"] = geo.local.nome if geo.local else None
        if not geo.permitido:
            dados["bloqueio"] = {
                "motivo": geo.motivo,
                "mensagem": geo.mensagem,
                "distancia_m": round(geo.distancia_metros) if geo.distancia_metros is not None else None,
                "raio_m": geo.local.raio_metros if geo.local else None,
            }
    return dados
