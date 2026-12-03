import pandas as pd
import subprocess
from io import BytesIO

import duckdb
from tempfile import TemporaryDirectory

from pathlib import Path
from prefect import task, get_run_logger
from prefect.cache_policies import NO_CACHE

from pipelines.constants import URL, BUCKET_NAME, RAW_PREFIX
from pipelines.scraper import ScrapingClient
from pipelines.storage import StorageClient
from pipelines.engine import ELTEngine


@task(name="Get links")
def get_links() -> dict:
    client = ScrapingClient(URL)
    
    return client.get_links()


@task(name="Extract Data")
def extract_data(url: str) -> pd.DataFrame:

    client = ScrapingClient(URL)
    content = client.download_data(url)
    df = client.read_file(content, url)

    return df





@task(name="Ensure Bucket", cache_policy=NO_CACHE)
def ensure_bucket() -> None:

    client = StorageClient()

    client.ensure_bucket_exists(BUCKET_NAME)


@task(name="List Objects", cache_policy=NO_CACHE)
def list_objects() -> set[str]:

    client = StorageClient()

    objects = client.list_objects(bucket_name=BUCKET_NAME, prefix=RAW_PREFIX)

    return set(objects)


@task(name="Upload Parquet", cache_policy=NO_CACHE)
def upload_parquet(
    df: pd.DataFrame,
    ano: str,
    mes: str
) -> None:

    logger = get_run_logger()
    client = StorageClient()

    object_name = f"{RAW_PREFIX}terceirizados_{ano}-{mes}.parquet"

    with BytesIO() as buffer:

        df.to_parquet(
            buffer,
            engine="pyarrow",
            index=False
        )

        client.upload_buffer(
            BUCKET_NAME,
            object_name,
            buffer
        )

    logger.info(f"Parquet enviado: {object_name}")

@task(name="Build Bronze", cache_policy=NO_CACHE)
def build_bronze() ->Path:
    engine = ELTEngine()
    file_path = engine.create_bronze()
    engine.validate_bronze()
    return file_path

@task(name="Upload Bronze", cache_policy=NO_CACHE)
def upload_bronze(file_path: Path) -> None:
    client = StorageClient()

    client.upload_file(
        bucket_name=BUCKET_NAME,
        object_name=f"bronze/{file_path.name}",
        file_path=str(file_path)
    )


@task(name="Build Silver", cache_policy= NO_CACHE)
def build_silver() -> Path:

    output_dir = Path('data/silver')
    output_dir.mkdir(parents=True, exist_ok=True)

    subprocess.run(
        [
            "dbt", "build",
            "--project-dir", "dbt",
            "--profiles-dir", "dbt",
            "--select", "terceirizados_silver"
        ], check=True)

    return output_dir/"terceirizados-silver.duckdb"

@task(name="Upload Silver", cache_policy=NO_CACHE)
def upload_silver(file_path: Path) -> None:

    client = StorageClient()

    client.upload_file(bucket_name=BUCKET_NAME, object_name=f"silver/{file_path.name}", file_path=str(file_path))


@task(name="Build Gold", cache_policy=NO_CACHE)
def build_gold() -> Path:

    output_dir = Path("data/gold")
    output_dir.mkdir(parents=True, exist_ok=True)

    subprocess.run(
        [
            "dbt", "build",
            "--project-dir", "dbt",
            "--profiles-dir", "dbt",
            "--target", "gold",
            "--select", "terceirizados_gold"
        ],
        check=True
    )

    return output_dir / "terceirizados-gold.duckdb"


@task(name="Upload Gold", cache_policy=NO_CACHE)
def upload_gold(file_path: Path) -> None:

    client = StorageClient()

    client.upload_file(
        bucket_name=BUCKET_NAME,
        object_name=f"gold/{file_path.name}",
        file_path=str(file_path)
    )

@task(name="Get Pending Periods", cache_policy=NO_CACHE)
def get_pending_periods() -> list[str]:

    logger = get_run_logger()
    client = StorageClient()

    raw_periods = {
        Path(key).stem.removeprefix("terceirizados_")
        for key in client.list_objects(BUCKET_NAME, RAW_PREFIX)
        if key.endswith(".parquet")
    }

    gold_key = "gold/terceirizados-gold.duckdb"

    if gold_key not in client.list_objects(BUCKET_NAME, "gold/"):
        return sorted(raw_periods)

    with TemporaryDirectory() as temp_dir:

        gold_path = Path(temp_dir) / "gold.duckdb"

        client.download_file(
            BUCKET_NAME,
            gold_key,
            str(gold_path)
        )

        with duckdb.connect(str(gold_path), read_only=True) as conn:

            rows = conn.execute("""
                SELECT DISTINCT
                    STRFTIME(mes_referencia_data, '%Y-%m')
                FROM terceirizados_gold
            """).fetchall()

    gold_periods = {row[0] for row in rows}

    pending_periods = sorted(raw_periods - gold_periods)

    logger.info(f"Períodos pendentes: {pending_periods}")

    return pending_periods