
from prefect import flow, get_run_logger

from pipelines.constants import MES_MAP, RAW_PREFIX

from pipelines.tasks import (
    get_links,
    extract_data,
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


def _process_file(ano: str, mes: str, url: str) -> None:

    df = extract_data(url)
    upload_parquet(df, ano, mes)
    
    
@flow(name="pipeline-raw-terceirizados", log_prints=True)
def raw_terceirizados_flow():

    logger = get_run_logger()

    ensure_bucket()

    existing_objects = set(list_objects())
    links = get_links()

    for ano, meses in sorted(links.items()):
        for mes, url in meses.items():

            if not _is_valid_file(ano, mes, url):
                continue

            mes_numero = MES_MAP[mes]

            object_name = f"{RAW_PREFIX}terceirizados_{ano}-{mes_numero}.parquet"

            if object_name in existing_objects:
                logger.info(f"Arquivo já processado: {ano}/{mes}")
                continue

            _process_file(ano, mes_numero, url)

            existing_objects.add(object_name)

    logger.info("Pipeline Raw concluído com sucesso.")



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

@flow(name="pipeline-terceirizados", log_prints=True)
def terceirizados_pipeline():

    raw_terceirizados_flow()
    bronze_terceirizados_flow()
    silver_terceirizados_flow()
    gold_terceirizados_flow()


if __name__ == "__main__":

    terceirizados_pipeline()