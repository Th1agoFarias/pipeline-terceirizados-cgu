import re
import time
import io
import logging

import requests
import pandas as pd

from tqdm import tqdm
from bs4 import BeautifulSoup
from urllib.parse import urljoin

from pipelines.constants import EXPECTED_COLUMNS, MES_MAP

logger = logging.getLogger(__name__)


class ScrapingClient:

    def __init__(self, url: str):
        self.url = url

    def get_links(self) -> dict:

        logger.info("Iniciando mapeamento dos arquivos.")

        response = requests.get(self.url, timeout=60)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        dados = {}

        for h3 in soup.find_all("h3"):

            ano = h3.get_text(strip=True)

            if not re.match(r"^\d{4}$", ano):
                continue

            dados[ano] = {}

            ul = h3.find_next_sibling("ul")

            if not ul:
                continue

            for a in ul.find_all("a", href=True):

                mes = a.get_text(strip=True).title()

                if not mes:
                    continue

                dados[ano][mes] = urljoin(
                    self.url, a["href"]
                )

        logger.info(f"Mapeamento concluído. Anos: {list(dados.keys())}")

        return dados

    def _download_content(self, url: str) -> bytes:

        with requests.get(
            url,
            stream=True,
            timeout=120,
            headers={"Accept-Encoding": "identity"}
        ) as response:

            response.raise_for_status()

            total = int(response.headers.get("Content-Length", 0))

            with io.BytesIO() as content, tqdm(
                total=total or None,
                unit="B",
                unit_scale=True,
                desc="Download"
            ) as progress:

                for chunk in response.iter_content(chunk_size=8192):

                    if not chunk:
                        continue

                    content.write(chunk)
                    progress.update(len(chunk))

                logger.info("Download concluído com sucesso.")

                return content.getvalue()

    def download_data(self, url: str, max_retries: int = 5) -> bytes:

        if max_retries < 1:
            raise ValueError("Quantidade de tentativas inválida.")

        for attempt in range(1, max_retries + 1):

            try:
                logger.info(
                    f"Iniciando download. Tentativa {attempt}/{max_retries}"
                )

                return self._download_content(url)

            except requests.exceptions.RequestException as e:

                logger.warning(
                    f"Tentativa {attempt}/{max_retries}: {e}"
                )

                if attempt == max_retries:
                    logger.error("Todas as tentativas falharam.")
                    raise

                time.sleep(2 ** attempt)

    def _read_csv(self, content: bytes) -> pd.DataFrame:

        encodings = ("utf-8-sig", "latin-1")

        for encoding in encodings:

            try:
                df = pd.read_csv(
                    io.BytesIO(content),
                    sep=";",
                    encoding=encoding,
                    header=None,
                    dtype=str
                )

                logger.info(f"Encoding utilizado: {encoding}")

                return df

            except UnicodeDecodeError:
                logger.warning(f"Falha no encoding: {encoding}")

        raise ValueError("Encoding não reconhecido.")

    def _normalize_header(self, df: pd.DataFrame) -> pd.DataFrame:

        if df.empty:
            raise ValueError("Arquivo vazio.")

        if len(df.columns) != len(EXPECTED_COLUMNS):
            raise ValueError("Quantidade de colunas inválida.")

        first_row = df.iloc[0].astype(str).str.strip().tolist()

        df.columns = EXPECTED_COLUMNS

        if first_row == EXPECTED_COLUMNS:
            return df.iloc[1:].reset_index(drop=True)

        first_record = df.iloc[0]

        if (
            str(first_record["id_terc"]).isdigit()
            and str(first_record["Num_Mes_Carga"]).zfill(2) in MES_MAP.values()
            and str(first_record["Ano_Carga"]).isdigit()
        ):
            logger.warning("Arquivo sem cabeçalho identificado.")

            return df

        raise ValueError("Cabeçalho não reconhecido.")

    def _validate_schema(self, df: pd.DataFrame) -> None:

        if df.empty:
            raise ValueError("DataFrame vazio.")

        if df.columns.tolist() != EXPECTED_COLUMNS:
            raise ValueError("Schema diferente do esperado.")

        logger.info("Schema validado com sucesso.")

    def read_file(self, content: bytes, url: str) -> pd.DataFrame:

        if url.lower().endswith(".xlsx"):

            df = pd.read_excel(
                io.BytesIO(content),
                engine="openpyxl",
                dtype=str
            )

        elif url.lower().endswith(".csv"):

            df = self._read_csv(content)
            df = self._normalize_header(df)

        else:
            raise ValueError("Formato de arquivo não suportado.")

        self._validate_schema(df)

        return df