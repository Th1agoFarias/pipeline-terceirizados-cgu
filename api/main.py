import asyncio
import logging

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException

from api.database import load_data, gold_lock
from api.routes import router, cache, cache_lock

@asynccontextmanager
async def lifespan(app: FastAPI):

    await asyncio.to_thread(load_data)

    yield


app = FastAPI(
    title="API de Terceirizados",
    version="1.0.0",
    lifespan=lifespan
)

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
    try:
        with gold_lock:
            load_data()
        with cache_lock:
            cache.clear()
        return {"status": "dados atualizados com sucesso"}
    except Exception:
        
        logging.getLogger("uvicorn.error").exception(
            "Erro ao atualizar a Gold."
        )

        raise HTTPException(
            status_code=500,
            detail="Erro ao atualizar a base de dados."
        ) 

