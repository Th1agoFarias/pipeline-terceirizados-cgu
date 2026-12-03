import duckdb
import logging

from threading import Lock
from api.config import DB_PATH, GOLD_OBJECT
from pipelines.storage import StorageClient
from pipelines.constants import BUCKET_NAME

logger = logging.getLogger("uvicorn.error")

gold_lock = Lock()

def get_connection():
    return duckdb.connect(database=str(DB_PATH), read_only=True)


def load_data():

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    temp_path = DB_PATH.with_suffix(".duckdb.tmp")

    try:
        client = StorageClient()

        client.download_file(
            BUCKET_NAME,
            GOLD_OBJECT,
            str(temp_path)
        )

        temp_path.replace(DB_PATH)

        logger.info(f"Arquivo carregado: {DB_PATH}")
    finally:
       temp_path.unlink(missing_ok=True)