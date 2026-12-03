from contextlib import asynccontextmanager

from fastapi import FastAPI

from api.routes import router
from api.database import load_data


@asynccontextmanager
async def lifespan(app: FastAPI):

    load_data()

    yield


app = FastAPI(
    title="API de Terceirizados",
    version="1.0.0",
    lifespan=lifespan
)

app.include_router(router)