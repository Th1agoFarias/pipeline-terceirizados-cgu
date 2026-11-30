import duckdb

from pathlib import Path

import os

from dotenv import load_dotenv
from urllib.parse import urlparse

import logging

from pipelines.constants import BUCKET_NAME, RAW_PREFIX, EXPECTED_COLUMNS

logger = logging.getLogger(__name__)

load_dotenv()

class ELTEngine:

    def __init__(self):

        self.output_dir = Path("data/bronze")

        self.output_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        self.bronze_path = (
            self.output_dir/ "terceirizados-bronze.duckdb"
        )

    def connect(self):
        return duckdb.connect(str(self.bronze_path))


    def configure_s3(self, conn):

        conn.execute("INSTALL httpfs")
        conn.execute("LOAD httpfs")

        endpoint = urlparse(os.environ["S3_ENDPOINT_URL"])

        conn.execute("""
            CREATE OR REPLACE TEMPORARY SECRET rustfs (
                TYPE S3,
                KEY_ID ?,
                SECRET ?,
                REGION ?,
                ENDPOINT ?,
                URL_STYLE 'path',
                USE_SSL ?
            )
        """, [
            os.environ["S3_ACCESS_KEY"],
            os.environ["S3_SECRET_KEY"],
            os.getenv("S3_REGION", "us-east-1"),
            endpoint.netloc,
            endpoint.scheme == "https"
        ])

    
    def create_bronze(self) ->Path:

        conn = self.connect()

        try:
            self.configure_s3(conn)

            logger.info("Iniciando criação da camada Bronze")

            conn.execute(f"""
                CREATE OR REPLACE TABLE terceirizados AS
                SELECT *
                FROM read_parquet(
                    's3://{BUCKET_NAME}/{RAW_PREFIX}*.parquet',
                    union_by_name = true
                )
            """)

            logger.info("Camada Bronze criada com sucesso")

        finally:
            conn.close()

        return self.bronze_path
   

    def validate_bronze(self) -> None:

        conn = self.connect()

        try:
            self.configure_s3(conn)

            schema = conn.execute(
                "DESCRIBE terceirizados"
            ).df()

            if schema["column_name"].tolist() != EXPECTED_COLUMNS:
                raise ValueError("Schema da Bronze inválido.")

            bronze_total, invalid_records = conn.execute("""
                SELECT
                    COUNT(*),
                    COUNT(*) FILTER (
                        WHERE Ano_Carga IS NULL
                           OR Num_Mes_Carga IS NULL
                           OR TRIM(Ano_Carga) = ''
                           OR TRIM(Num_Mes_Carga) = ''
                    )
                FROM terceirizados
            """).fetchone()

            if bronze_total == 0:
                raise ValueError("Tabela Bronze vazia.")

            if invalid_records > 0:
                raise ValueError(
                    f"Registros sem período: {invalid_records}"
                )

            raw_total = conn.execute(f"""
                SELECT COUNT(*)
                FROM read_parquet(
                    's3://{BUCKET_NAME}/{RAW_PREFIX}*.parquet',
                    union_by_name=true
                )
            """).fetchone()[0]

            if raw_total != bronze_total:
                raise ValueError(
                    f"Divergência: Raw={raw_total}, Bronze={bronze_total}"
                )

            logger.info(f"Total de registros: {bronze_total}")
            logger.info("Camada Bronze validada com sucesso.")

        finally:
            conn.close()
    
