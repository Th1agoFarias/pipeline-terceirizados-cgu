import duckdb

from pathlib import Path

import os

from dotenv import load_dotenv
from urllib.parse import urlparse

import logging

from pipelines.constants import BUCKET_NAME, RAW_PREFIX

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

            total = conn.execute("""
                SELECT COUNT(*)
                FROM terceirizados
            """).fetchone()[0]

            logger.info(f"Total de registros: {total}")

            schema = conn.execute("""
                DESCRIBE terceirizados
            """).df()

            print(schema)

            periodos = conn.execute("""
                SELECT
                    Ano_Carga,
                    Num_Mes_Carga,
                    COUNT(*) AS total_registros
                FROM terceirizados
                GROUP BY Ano_Carga, Num_Mes_Carga
                ORDER BY Ano_Carga, Num_Mes_Carga
            """).df()

            print(periodos)

        finally:

            conn.close()