from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from api.main import app
from api.routes import cache, cache_lock




@pytest.fixture
def client():

    with cache_lock:
        cache.clear()

    with patch("api.main.load_data"):
        with TestClient(app) as test_client:
            yield test_client

    with cache_lock:
        cache.clear()


@pytest.fixture
def mock_connection():

    conn = MagicMock()

    with patch("api.routes.get_connection") as mock_db:

        mock_db.return_value.__enter__.return_value = conn

        yield conn, mock_db




SAMPLE_ROW_FULL = {
    "id_terceirizado": 1,
    "orgao_superior_sigla": "MEC",
    "cnpj": "12345678000100",
    "cpf": "***.123.456-**",
    "terceirizado_nome": "Funcionario Teste",
    "categoria_profissional_nome": "Auxiliar Administrativo",
    "escolaridade_nome": "Ensino Medio",
    "jornada_quantidade": 40,
    "salario_mensal_valor": Decimal("1500.00"),
    "custo_mensal_valor": Decimal("3000.00"),
    "empresa_razao_social_nome": "Empresa Teste",
    "contrato_numero": "CT-001",
    "orgao_sigla": "MEC",
    "orgao_nome": "Ministerio da Educacao",
    "orgao_codigo_siafi": "26401",
    "orgao_codigo_siape": "26241",
    "unidade_gestora_codigo": "153004",
    "unidade_gestora_nome": "Universidade Teste",
    "unidade_gestora_sigla": "UT",
    "unidade_prestacao_nome": "Secretaria",
    "mes_carga_numero": 1,
    "mes_carga_nome": "Janeiro",
    "ano_carga": 2025,
    "mes_referencia_data": date(2025, 1, 1)
}


def configure_list(conn):

    conn.execute.return_value.fetchone.return_value = (5,)

    conn.execute.return_value.fetchall.return_value = [
        (3, "MEC", "12345678000100", "***.123.456-**"),
        (4, "MEC", "12345678000100", "***.456.789-**")
    ]

    conn.description = [
        ("id_terceirizado",),
        ("orgao_superior_sigla",),
        ("cnpj",),
        ("cpf",)
    ]


def configure_detail(conn):

    conn.execute.return_value.fetchone.return_value = tuple(
        SAMPLE_ROW_FULL.values()
    )

    conn.description = [
        (column,) for column in SAMPLE_ROW_FULL
    ]



def test_list_rejects_invalid_page(client):

    response = client.get("/terceirizados?page=0")

    assert response.status_code == 422


def test_list_rejects_oversized_page(client):

    response = client.get("/terceirizados?page_size=200")

    assert response.status_code == 422


def test_get_rejects_invalid_id(client):

    response = client.get("/terceirizados/abc")

    assert response.status_code == 422




def test_list_returns_paginated_response(
    client, mock_connection
):

    conn, mock_db = mock_connection

    configure_list(conn)

    response = client.get(
        "/terceirizados?page=2&page_size=2"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_count"] == 5
    assert data["total_pages"] == 3
    assert data["page"] == 2
    assert data["page_size"] == 2
    assert len(data["items"]) == 2

    assert data["items"][0] == {
        "id_terceirizado": 3,
        "orgao_superior_sigla": "MEC",
        "cnpj": "12345678000100",
        "cpf": "***.123.456-**"
    }

    assert conn.execute.call_args.args[1] == [2, 2]

    mock_db.assert_called_once()




def test_get_existing_terceirizado(
    client, mock_connection
):

    conn, mock_db = mock_connection

    configure_detail(conn)

    response = client.get("/terceirizados/1")

    assert response.status_code == 200

    data = response.json()

    expected = {
        **SAMPLE_ROW_FULL,
        "salario_mensal_valor": "1500.00",
        "custo_mensal_valor": "3000.00",
        "mes_referencia_data": "2025-01-01"
    }

    assert len(data) == 24
    assert data == expected

    assert conn.execute.call_args.args[1] == [1]

    mock_db.assert_called_once()



def test_get_nonexistent_terceirizado(
    client, mock_connection
):

    conn, mock_db = mock_connection

    conn.execute.return_value.fetchone.return_value = None

    response = client.get("/terceirizados/999999")

    assert response.status_code == 404

    assert "não encontrado" in response.json()["detail"].lower()

    mock_db.assert_called_once()




@pytest.mark.parametrize(
    "endpoint, configure",
    [
        (
            "/terceirizados?page=2&page_size=2",
            configure_list
        ),
        (
            "/terceirizados/1",
            configure_detail
        )
    ],
    ids=["listagem", "detalhes"]
)
def test_cache_reuses_response(
    client, mock_connection, endpoint, configure
):

    conn, mock_db = mock_connection

    configure(conn)

    first_response = client.get(endpoint)
    second_response = client.get(endpoint)

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    assert first_response.json() == second_response.json()

    mock_db.assert_called_once()




@pytest.mark.parametrize(
    "endpoint, configure",
    [
        (
            "/terceirizados?page=2&page_size=2",
            configure_list
        ),
        (
            "/terceirizados/1",
            configure_detail
        )
    ],
    ids=["listagem", "detalhes"]
)
def test_refresh_invalidates_cache(
    client, mock_connection, endpoint, configure
):

    conn, mock_db = mock_connection

    configure(conn)

    first_response = client.get(endpoint)

    assert first_response.status_code == 200

    cached_response = client.get(endpoint)

    assert cached_response.status_code == 200

    mock_db.assert_called_once()

    with patch("api.main.load_data") as mock_load:

        refresh_response = client.post("/admin/refresh")

        assert refresh_response.status_code == 200

        mock_load.assert_called_once()

    updated_response = client.get(endpoint)

    assert updated_response.status_code == 200

    assert mock_db.call_count == 2