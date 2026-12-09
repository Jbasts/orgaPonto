"""Enumerações usadas pelas entidades."""
import enum


class Perfil(str, enum.Enum):
    FUNCIONARIO = "FUNCIONARIO"
    ADMIN = "ADMIN"


class TipoMarcacao(str, enum.Enum):
    ENTRADA = "ENTRADA"
    SAIDA_ALMOCO = "SAIDA_ALMOCO"
    VOLTA_ALMOCO = "VOLTA_ALMOCO"
    SAIDA = "SAIDA"


class OrigemMarcacao(str, enum.Enum):
    LOGIN_AUTOMATICO = "LOGIN_AUTOMATICO"
    MANUAL = "MANUAL"
    AJUSTE_ADMIN = "AJUSTE_ADMIN"


class CategoriaJustificativa(str, enum.Enum):
    ESQUECIMENTO = "ESQUECIMENTO"
    ATESTADO = "ATESTADO"
    SERVICO_EXTERNO = "SERVICO_EXTERNO"
    PROBLEMA_APP = "PROBLEMA_APP"
    ATRASO = "ATRASO"
    OUTRO = "OUTRO"


class StatusJustificativa(str, enum.Enum):
    PENDENTE = "PENDENTE"
    APROVADA = "APROVADA"
    RECUSADA = "RECUSADA"


class TipoOcorrencia(str, enum.Enum):
    FERIAS = "FERIAS"
    ATESTADO = "ATESTADO"
    FOLGA = "FOLGA"
    FERIADO = "FERIADO"
