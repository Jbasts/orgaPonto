"""Cerca virtual: a distância é sempre calculada no servidor."""
from dataclasses import dataclass

from app.entities import Funcionario, Local
from app.repositories.local_repository import LocalRepository
from app.services import auditoria_service, eventos
from app.services.contexto import Contexto, Coordenadas
from app.utils.geo import haversine_metros

SEM_LOCALIZACAO = "SEM_LOCALIZACAO"
PRECISAO_BAIXA = "PRECISAO_BAIXA"
FORA_DO_RAIO = "FORA_DO_RAIO"
SEM_LOCAL = "SEM_LOCAL_CADASTRADO"

MENSAGENS = {
    SEM_LOCALIZACAO: "Ative a localização do celular para registrar o ponto.",
    PRECISAO_BAIXA: "O sinal de GPS está impreciso. Vá para perto de uma janela e tente de novo.",
    FORA_DO_RAIO: "Você está fora da área da empresa.",
    SEM_LOCAL: "Nenhum local de trabalho cadastrado para você. Fale com o RH.",
}


@dataclass(frozen=True)
class ResultadoGeofence:
    permitido: bool
    motivo: str | None = None
    distancia_metros: float | None = None
    local: Local | None = None

    @property
    def mensagem(self) -> str | None:
        return MENSAGENS.get(self.motivo) if self.motivo else None


def avaliar(local: Local | None, coords: Coordenadas | None) -> ResultadoGeofence:
    """Regra pura: precisão mínima e raio do local."""
    if coords is None:
        return ResultadoGeofence(False, SEM_LOCALIZACAO)
    if local is None or not local.ativo:
        return ResultadoGeofence(False, SEM_LOCAL)
    distancia = haversine_metros(coords.latitude, coords.longitude, local.latitude, local.longitude)
    if coords.precisao > local.precisao_maxima_metros:
        return ResultadoGeofence(False, PRECISAO_BAIXA, distancia, local)
    if distancia > local.raio_metros:
        return ResultadoGeofence(False, FORA_DO_RAIO, distancia, local)
    return ResultadoGeofence(True, None, distancia, local)


def validar_para_funcionario(
    funcionario: Funcionario, coords: Coordenadas | None, contexto: Contexto, acao: str
) -> ResultadoGeofence:
    """Avalia no local do funcionário e grava o bloqueio no audit_log."""
    local = LocalRepository.buscar_por_id(funcionario.local_id) if funcionario.local_id else None
    resultado = avaliar(local, coords)
    if not resultado.permitido:
        evento = eventos.SEM_LOCALIZACAO if coords is None else eventos.MARCACAO_BLOQUEADA_FORA_AREA
        auditoria_service.registrar(
            evento, contexto, funcionario_id=funcionario.id, coordenadas=coords,
            detalhe={
                "acao": acao, "motivo": resultado.motivo,
                "distancia_m": round(resultado.distancia_metros) if resultado.distancia_metros is not None else None,
                "precisao_m": coords.precisao if coords else None,
                "local_id": local.id if local else None,
            },
        )
    return resultado


def verificar_local_mais_proximo(coords: Coordenadas) -> ResultadoGeofence:
    """Pré-login: compara com o local ativo mais próximo (sem gravar log)."""
    locais = LocalRepository.listar(apenas_ativos=True)
    if not locais:
        return ResultadoGeofence(False, SEM_LOCAL)
    resultados = [avaliar(local, coords) for local in locais]
    return min(resultados, key=lambda r: r.distancia_metros or 0)
