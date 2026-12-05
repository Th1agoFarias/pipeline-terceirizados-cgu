import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

DB_PATH = Path("data/api/terceirizados-gold.duckdb")

GOLD_OBJECT = "gold/terceirizados-gold.duckdb"

API_PORT = 8000
CACHE_TTL = 300
CACHE_MAXSIZE = 200


OTEL_ENABLED = os.getenv("OTEL_ENABLED", "false").lower() == "true"
OTEL_SERVICE_NAME = os.getenv("OTEL_SERVICE_NAME", "terceirizados-api")
OTEL_EXPORTER_OTLP_ENDPOINT = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4318")