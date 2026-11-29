import os

from dotenv import load_dotenv

load_dotenv()

BUCKET_NAME = os.environ["S3_BUCKET"]
RAW_PREFIX = "raw/"

URL = "https://www.gov.br/cgu/pt-br/acesso-a-informacao/dados-abertos/arquivos/terceirizados"

MES_MAP = {
    "Janeiro": "01",
    "Maio": "05",
    "Setembro": "09"
}


EXPECTED_COLUMNS = [
    "id_terc",
    "sg_orgao_sup_tabela_ug",
    "cd_ug_gestora",
    "nm_ug_tabela_ug",
    "sg_ug_gestora",
    "nr_contrato",
    "nr_cnpj",
    "nm_razao_social",
    "nr_cpf",
    "nm_terceirizado",
    "nm_categoria_profissional",
    "nm_escolaridade",
    "nr_jornada",
    "nm_unidade_prestacao",
    "vl_mensal_salario",
    "vl_mensal_custo",
    "Num_Mes_Carga",
    "Mes_Carga",
    "Ano_Carga",
    "sg_orgao",
    "nm_orgao",
    "cd_orgao_siafi",
    "cd_orgao_siape"
]



