from pathlib import Path

from prefect import flow, get_run_logger

from pipelines.constants import MES_MAP, RAW_PREFIX

from pipelines.tasks import (
    get_links,
    extract_data,
    save_parquet,
    is_processed,
    ensure_bucket,
    list_objects,
    upload_parquet,
    build_bronze,
    upload_bronze, 
    build_silver, 
    upload_silver,
    build_gold, 
    upload_gold
)


def _is_valid_file(ano: str, mes: str, url: str) -> bool:

    logger = get_run_logger()

    if mes not in MES_MAP:
        return False

    if not url.lower().endswith((".csv", ".xlsx")):
        logger.warning(f"Formato não suportado: {ano}/{mes}")
        return False
    return True


def _process_file(ano:str, mes:str, url: str, filename: str) -> Path:
    logger = get_run_logger()

    if is_processed(ano, mes):

       logger.info(f"Reaproveitando arquivo local: {filename}")

       return Path("data/raw") / filename

    logger.info(f"Processando: {ano}/{mes}")

    df = extract_data(url)

    return save_parquet(df, ano, mes)
    
    
@flow(name="pipeline-raw-terceirizados", log_prints=True)
def raw_terceirizados_flow():

    logger = get_run_logger()

    ensure_bucket()

    objetos_existentes = list_objects()
    dados = get_links()

    for ano, periodos in sorted(dados.items()):

        for mes, url in periodos.items():

            if not _is_valid_file(ano, mes, url):
                continue

            mes_num = MES_MAP[mes]

            filename = f"terceirizados_{ano}-{mes_num}.parquet"
            object_name = f"{RAW_PREFIX}{filename}"

            if object_name in objetos_existentes:

                logger.info(f"Objeto já processado: {object_name}")

                continue

            file_path = _process_file(
                ano, mes_num, url, filename
            )

            upload_parquet(file_path)

            objetos_existentes.add(object_name)

    logger.info("Pipeline de ingestão concluído.")



@flow(name="pipeline-bronze-terceirizados", log_prints=True)
def bronze_terceirizados_flow():

    logger = get_run_logger()

    ensure_bucket()

    file_path = build_bronze()

    upload_bronze(file_path)

    logger.info("Pipeline Bronze concluído com sucesso.")

@flow(name="pipeline-silver-terceirizados", log_prints=True)
def silver_terceirizados_flow():
    logger = get_run_logger()
    ensure_bucket()
    file_path = build_silver()
    upload_silver(file_path)
    logger.info("Pipeline Silver concluído com sucesso.")

@flow(name='pipeline-gold-terceirizados', log_prints=True)
def gold_terceirizados_flow():

    logger = get_run_logger()

    ensure_bucket()

    file_path = build_gold()

    upload_gold(file_path)

    logger.info("Pipeline Gold concluído com sucesso.")

if __name__ == "__main__":

    raw_terceirizados_flow()
    bronze_terceirizados_flow()
    silver_terceirizados_flow()
    gold_terceirizados_flow()