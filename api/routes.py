import logging

from fastapi import APIRouter, Query, HTTPException

from api.database import get_connection
from api.schemas import PaginatedResponse, TerceirizadoFull
from threading import Lock
from cachetools import TTLCache, cached
from api.config import CACHE_TTL, CACHE_MAXSIZE



router = APIRouter(
    prefix="/terceirizados",
    tags=["Terceirizados"]
)

cache = TTLCache(
    maxsize=CACHE_MAXSIZE,
    ttl=CACHE_TTL
)

cache_lock = Lock()

logger = logging.getLogger("uvicorn.error")

@router.get("", response_model=PaginatedResponse)
@cached(cache=cache, key=lambda page, page_size: ("list", page, page_size), lock=cache_lock)
def list_terceirizados(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100)
):

    offset = (page - 1) * page_size

    logger.info(
        f"CACHE MISS - Listagem: page={page}, page_size={page_size}"
    )
    
    with get_connection() as conn:

        total = conn.execute("""
            SELECT COUNT(*)
            FROM terceirizados_gold
        """).fetchone()[0]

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

    return PaginatedResponse(
        total_count=total,
        page=page,
        page_size=page_size,
        items=items
    )


@router.get("/{id_terceirizado}", response_model=TerceirizadoFull)
@cached(cache=cache, key=lambda id_terceirizado: ("get", id_terceirizado), lock=cache_lock)
def get_terceirizado(id_terceirizado: int):

    logger.info(
        f"CACHE MISS - Terceirizado: {id_terceirizado}"
    )   
    
    with get_connection() as conn:

        result = conn.execute("""
            SELECT *
            FROM terceirizados_gold
            WHERE id_terceirizado = ?
        """, [id_terceirizado]).fetchone()

        if result is None:
            raise HTTPException(
                status_code=404, 
                detail="Terceirizado não encontrado."
            )

        columns = [col[0] for col in conn.description]
        
        return dict(zip(columns, result))
          