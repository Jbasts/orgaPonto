"""Cálculos geográficos."""
from math import asin, cos, radians, sin, sqrt

RAIO_TERRA_M = 6_371_000


def haversine_metros(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Distância em metros entre dois pontos (fórmula de haversine)."""
    dlat = radians(lat2 - lat1)
    dlng = radians(lng2 - lng1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlng / 2) ** 2
    return 2 * RAIO_TERRA_M * asin(sqrt(a))
