import asyncio
import logging

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, logger

from api.database import load_data, gold_lock
from api.routes import router, cache, cache_lock
from api.telemetry import (
setup_telemetry,
    shutdown_telemetry
)

from opentelemetry import trace
from time import perf_counter

tracer = trace.get_tracer(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):

    provider = setup_telemetry(app)

    try:

        await asyncio.to_thread(load_data)

        yield

    finally:

        shutdown_telemetry(provider)


app = FastAPI(
    title="API de Terceirizados",
    version="1.0.0",
    lifespan=lifespan
)

provider = setup_telemetry(app)

app.include_router(router)


@app.post(
    "/admin/refresh",
    tags=["Admin"],
    summary="Atualizar os dados",
    description="Sincroniza o banco Gold com o RustFS e limpa o cache.",
    responses={
        500: {
            "description": "Erro ao atualizar a Gold."
        }
    }
)

def refresh_data():

    start = perf_counter()

    try:
        with tracer.start_as_current_span("gold.refresh") as span, gold_lock:

            span.set_attribute(
                "gold.lock.wait_ms",
                (perf_counter() - start) * 1000
            )

            load_data()

            with tracer.start_as_current_span("cache.clear") as cache_span, cache_lock:

                entries = len(cache)
                cache.clear()

                cache_span.set_attribute(
                    "cache.entries_removed", entries
                )

        return {"status": "dados atualizados com sucesso"}

    except Exception:

        logger.exception("Erro ao atualizar a Gold.")

        raise HTTPException(
            status_code=500,
            detail="Erro ao atualizar a base de dados."
        )
