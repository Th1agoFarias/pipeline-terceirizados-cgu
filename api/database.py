import duckdb
from api.config import DB_PATH

def get_connection():
    return duckdb.connect(database=str(DB_PATH), read_only=True)