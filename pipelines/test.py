import logging

from pipelines.scraper import ScrapingClient
from pipelines.constants import URL, EXPECTED_COLUMNS

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)


def test_scraper():

    client = ScrapingClient(URL)

    # Testar mapeamento dos links
    links = client.get_links()

    assert links, "Nenhum link encontrado."

    logger.info(f"Anos encontrados: {list(links.keys())}")

    periodos = [
        ("2019", "Janeiro"),
        ("2019", "Maio"),
        ("2023", "Janeiro"),
        ("2025", "Janeiro"),
        ("2026", "Setembro")
    ]

    for ano, mes in periodos:

        logger.info(f"Testando período: {ano}/{mes}")

        # Validar existência do link
        assert ano in links, f"Ano não encontrado: {ano}"
        assert mes in links[ano], f"Mês não encontrado: {mes}"

        url = links[ano][mes]

        # Testar download
        content = client.download_data(url)

        assert isinstance(content, bytes)
        assert content, "Download vazio."

        # Testar leitura e normalização
        df = client.read_file(content, url)

        # Validar DataFrame
        assert not df.empty, "DataFrame vazio."

        assert df.columns.tolist() == EXPECTED_COLUMNS, (
            f"Schema inválido: {ano}/{mes}"
        )

        assert df["Ano_Carga"].astype(str).eq(ano).all(), (
            f"Ano de referência inválido: {ano}/{mes}"
        )

        logger.info(
            f"Período validado: {ano}/{mes} | "
            f"Registros: {len(df)} | "
            f"Colunas: {len(df.columns)}"
        )

    logger.info("Todos os testes foram concluídos com sucesso.")


if __name__ == "__main__":
    test_scraper()