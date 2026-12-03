from datetime import date
from decimal import Decimal

from pydantic import BaseModel


class TerceirizadoBase(BaseModel):

    id_terceirizado: int
    orgao_superior_sigla: str | None = None
    cnpj: str | None = None
    cpf: str | None = None


class TerceirizadoFull(TerceirizadoBase):

    terceirizado_nome: str | None = None
    categoria_profissional_nome: str | None = None
    escolaridade_nome: str | None = None
    jornada_quantidade: int | None = None
    salario_mensal_valor: Decimal | None = None
    custo_mensal_valor: Decimal | None = None
    empresa_razao_social_nome: str | None = None
    contrato_numero: str | None = None
    orgao_sigla: str | None = None
    orgao_nome: str | None = None
    orgao_codigo_siafi: str | None = None
    orgao_codigo_siape: str | None = None
    unidade_gestora_codigo: str | None = None
    unidade_gestora_nome: str | None = None
    unidade_gestora_sigla: str | None = None
    unidade_prestacao_nome: str | None = None
    mes_carga_numero: int
    mes_carga_nome: str | None = None
    ano_carga: int
    mes_referencia_data: date


class PaginatedResponse(BaseModel):

    total_count: int
    total_pages: int
    page: int
    page_size: int
    items: list[TerceirizadoBase]