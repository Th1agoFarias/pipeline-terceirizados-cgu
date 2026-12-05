import logging

from functools import wraps
from threading import Lock
from time import perf_counter

from fastapi import APIRouter, Query, HTTPException
from cachetools import TTLCache, cached
from opentelemetry import trace

from api.database import get_connection, gold_lock
from api.schemas import PaginatedResponse, TerceirizadoFull
from api.config import CACHE_TTL, CACHE_MAXSIZE


logger = logging.getLogger("uvicorn.error")
tracer = trace.get_tracer(__name__)

router = APIRouter(
    prefix="/terceirizados",
    tags=["Terceirizados"]
)

cache = TTLCache(
    maxsize=CACHE_MAXSIZE,
    ttl=CACHE_TTL
)

cache_lock = Lock()


def lock_gold(func):

    @wraps(func)
    def wrapper(*args, **kwargs):

        start = perf_counter()

        with (
            gold_lock,
            tracer.start_as_current_span("cache.access") as span
        ):

            span.set_attribute(
                "gold.lock.wait_ms",
                (perf_counter() - start) * 1000
            )

            span.set_attribute(
                "cache.operation",
                func.__name__
            )

            before = func.cache_info()

            try:
                return func(*args, **kwargs)

            finally:
                after = func.cache_info()

                span.set_attribute(
                    "cache.hit",
                    after.hits > before.hits
                )

                span.set_attribute(
                    "cache.size",
                    after.currsize
                )

    return wrapper


@router.get(
    "",
    response_model=PaginatedResponse,
    summary="Listar terceirizados",
    description=(
        "Retorna os terceirizados com paginação "
        "e ordenação crescente por ID."
    ),
    responses={
        422: {"description": "Parâmetros inválidos."},
        500: {"description": "Erro interno ao consultar o banco."}
    }
)
@lock_gold
@cached(
    cache=cache,
    key=lambda page, page_size: ("list", page, page_size),
    lock=cache_lock,
    info=True
)
def list_terceirizados(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100)
):

    offset = (page - 1) * page_size

    logger.info(
        f"CACHE MISS - Listagem: page={page}, "
        f"page_size={page_size}"
    )

    with get_connection() as conn:

        with tracer.start_as_current_span("duckdb.count") as span:

            span.set_attribute("db.system", "duckdb")

            total = conn.execute("""
                SELECT COUNT(*)
                FROM terceirizados_gold
            """).fetchone()[0]

            span.set_attribute("db.total_records", total)

        with tracer.start_as_current_span("duckdb.list") as span:

            span.set_attribute("db.system", "duckdb")
            span.set_attribute("pagination.page", page)
            span.set_attribute("pagination.page_size", page_size)
            span.set_attribute("pagination.offset", offset)

            results = conn.execute("""
                SELECT
                    id_terceirizado,
                    orgao_superior_sigla,
                    cnpj,
                    cpf
                FROM terceirizados_gold
                ORDER BY id_terceirizado
                LIMIT ? OFFSET ?
            """, [page_size, offset]).fetchall()

            columns = [col[0] for col in conn.description]

            items = [dict(zip(columns, row)) for row in results]

            span.set_attribute("db.rows_returned", len(items))

    return PaginatedResponse(
        total_count=total,
        total_pages=(total + page_size - 1) // page_size,
        page=page,
        page_size=page_size,
        items=items
    )


@router.get(
    "/{id_terceirizado}",
    response_model=TerceirizadoFull,
    summary="Consultar terceirizado por ID",
    description="Retorna todos os campos do terceirizado na camada Gold.",
    responses={
        404: {"description": "Terceirizado não encontrado."},
        422: {"description": "ID inválido."},
        500: {"description": "Erro interno ao consultar o banco."}
    }
)
@lock_gold
@cached(
    cache=cache,
    key=lambda id_terceirizado: ("get", id_terceirizado),
    lock=cache_lock,
    info=True
)
def get_terceirizado(id_terceirizado: int):

    logger.info(
        f"CACHE MISS - Terceirizado: {id_terceirizado}"
    )

    with (
        get_connection() as conn,
        tracer.start_as_current_span("duckdb.get") as span
    ):

        span.set_attribute("db.system", "duckdb")

        result = conn.execute("""
            SELECT *
            FROM terceirizados_gold
            WHERE id_terceirizado = ?
        """, [id_terceirizado]).fetchone()

        span.set_attribute(
            "db.record_found",
            result is not None
        )

        span.set_attribute(
            "db.rows_returned",
            1 if result is not None else 0
        )

        columns = [col[0] for col in conn.description]

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Terceirizado não encontrado."
        )

    return dict(zip(columns, result))