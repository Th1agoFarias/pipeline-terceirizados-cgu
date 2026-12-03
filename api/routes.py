from fastapi import APIRouter, Query, HTTPException

from api.database import get_connection
from api.schemas import PaginatedResponse, TerceirizadoFull



router = APIRouter(
    prefix="/terceirizados",
    tags=["Terceirizados"]
)


@router.get("", response_model=PaginatedResponse)
def list_terceirizados(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100)
):

    offset = (page - 1) * page_size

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
def get_terceirizado(id_terceirizado: int):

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
          