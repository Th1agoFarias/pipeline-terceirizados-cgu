
# Pipeline ELT — Terceirizados CGU

Pipeline de Engenharia de Dados desenvolvido para ingestão, 
processamento, armazenamento e disponibilização dos dados públicos 
de trabalhadores terceirizados do Governo Federal, publicados 
pela Controladoria-Geral da União (CGU).

O projeto foi desenvolvido com base no desafio de Engenharia 
de Dados da IPLANRIO, utilizando arquitetura Medalhão, 
orquestração de workflows, testes de qualidade, API REST 
e observabilidade.

## Objetivo

Construir uma solução de dados capaz de:

- Identificar e coletar novos arquivos publicados pela CGU;
- Armazenar dados brutos em formato Parquet;
- Garantir a idempotência da ingestão;
- Consolidar e padronizar os dados utilizando DuckDB e dbt;
- Validar a qualidade dos dados;
- Disponibilizar os registros através de uma API REST;
- Monitorar o processamento e o desempenho das consultas;
- Automatizar a execução periódica do pipeline.

## Arquitetura

```mermaid
flowchart TD
    CGU["CGU - CSV e XLSX"]
    RAW["Raw - Parquet"]
    BRONZE["Bronze - DuckDB"]
    SILVER["Silver - dbt + DuckDB"]
    GOLD["Gold - dbt + DuckDB"]
    API["FastAPI"]
    CACHE["TTLCache"]
    CLIENT["Cliente / Swagger"]
    PREFECT["Prefect"]
    JAEGER["Jaeger"]

    CGU -->|Web Scraping| RAW
    RAW --> BRONZE
    BRONZE --> SILVER
    SILVER --> GOLD
    GOLD -->|RustFS| API
    API <--> CACHE
    API --> CLIENT
    API -.->|OpenTelemetry| JAEGER

    PREFECT -.-> RAW
    PREFECT -.-> BRONZE
    PREFECT -.-> SILVER
    PREFECT -.-> GOLD
```

O RustFS é utilizado como armazenamento de objetos 
compatível com S3 para persistir os arquivos Parquet 
e os bancos DuckDB das camadas Bronze, Silver e Gold.

## Tecnologias

| Tecnologia | Responsabilidade |
|---|---|
| Python | Desenvolvimento do pipeline |
| Prefect 3 | Orquestração e agendamento |
| Pandas | Leitura dos arquivos de origem |
| BeautifulSoup | Web scraping |
| PyArrow | Conversão para Parquet |
| Boto3 | Comunicação com armazenamento S3 |
| RustFS | Armazenamento de objetos |
| DuckDB | Processamento analítico |
| dbt Core | Transformação e qualidade dos dados |
| FastAPI | Disponibilização dos dados |
| Cachetools | Cache em memória |
| OpenTelemetry | Instrumentação da API |
| Jaeger | Visualização de traces |
| Pytest | Testes automatizados |
| Docker Compose | Containerização dos serviços |
| uv | Gerenciamento de dependências |

## Estrutura do projeto

```text
pipeline-terceirizados-cgu/
├── api/
│   ├── config.py
│   ├── database.py
│   ├── main.py
│   ├── routes.py
│   ├── schemas.py
│   └── telemetry.py
├── pipelines/
│   ├── constants.py
│   ├── deploy.py
│   ├── engine.py
│   ├── flows.py
│   ├── scraper.py
│   ├── storage.py
│   └── tasks.py
├── dbt/
│   ├── models/
│   │   ├── silver/
│   │   ├── gold/
│   │   ├── schema.yml
│   │   └── sources.yml
│   ├── tests/
│   ├── dbt_project.yml
│   └── profiles.yml
├── tests/
│   └── test_api.py
├── .dockerignore
├── .env.example
├── .gitignore
├── docker-compose.yml
├── Dockerfile.api
├── Dockerfile.pipeline
├── DEPLOYMENT.md
├── pyproject.toml
├── uv.lock
└── README.md
```

## Fonte de dados

Os dados são disponibilizados pela Controladoria-Geral 
da União (CGU), em arquivos CSV e XLSX.

- [Dados abertos — Terceirizados CGU](https://www.gov.br/cgu/pt-br/acesso-a-informacao/dados-abertos/arquivos/terceirizados)

A execução histórica validada contempla os períodos 
de janeiro, maio e setembro entre 2019 e 2026.

## Pipeline ELT

### Raw

Responsável pela extração e armazenamento dos dados 
de origem.

- Identificação dos links através de web scraping;
- Leitura dos arquivos CSV e XLSX;
- Preservação das colunas originais;
- Conversão para Parquet;
- Armazenamento no RustFS;
- Verificação dos períodos já processados.

### Bronze

Responsável pela consolidação dos arquivos Parquet 
em uma tabela DuckDB.

Os dados são armazenados preservando as 23 colunas 
originais, permitindo que as transformações sejam 
realizadas posteriormente.

### Silver

Responsável pelo tratamento e padronização dos dados 
utilizando dbt e DuckDB.

Principais transformações:

- Padronização dos nomes das colunas;
- Conversão dos tipos de dados;
- Remoção de espaços nas extremidades dos campos;
- Conversão dos valores monetários para DECIMAL(18,2);
- Preservação dos identificadores textuais;
- Construção da data de referência;
- Validação da quantidade de registros.

O modelo Silver possui 24 colunas.

### Gold

Camada final destinada ao consumo pela API REST.

Preserva os atributos e a granularidade da Silver, 
organizando os campos necessários para os endpoints 
de listagem e consulta individual.

A unicidade do identificador é validada através 
dos testes de qualidade do dbt.

## Idempotência

A camada Raw verifica a existência dos arquivos 
Parquet no armazenamento antes de realizar uma 
nova ingestão.

Cada período possui uma chave baseada no ano 
e mês de referência:

```text
raw/terceirizados_YYYY-MM.parquet
```

Caso o arquivo já exista, a etapa de extração 
é ignorada.

As camadas Bronze, Silver e Gold são reconstruídas 
integralmente, garantindo que os dados disponíveis 
na Raw sejam considerados no processamento.

A implementação não identifica automaticamente 
alterações no conteúdo de arquivos publicados 
novamente com a mesma chave.

## Armazenamento

```text
terceirizados/
├── raw/
│   └── terceirizados_YYYY-MM.parquet
├── bronze/
│   └── terceirizados-bronze.duckdb
├── silver/
│   └── terceirizados-silver.duckdb
└── gold/
    └── terceirizados-gold.duckdb
```

Cada camada processada possui seu próprio banco DuckDB, 
persistido no armazenamento de objetos.

Durante as transformações, o dbt utiliza o mecanismo 
ATTACH do DuckDB para acessar a camada anterior 
em modo somente leitura.

## Qualidade dos dados

Os testes foram implementados utilizando dbt.

| Teste | Silver | Gold |
|---|---|---|
| Identificador não nulo | Sim | Sim |
| Identificador único | — | Sim |
| Data de referência não nula | Sim | Sim |
| Ano da carga não nulo | Sim | — |
| Mês da carga não nulo | Sim | — |
| Valores de mês permitidos | Sim | — |
| Preservação da quantidade de registros | Sim | Sim |
| Validação da conversão monetária | Sim | — |

Total de 11 testes:

- 7 testes na camada Silver;
- 4 testes na camada Gold.

## API REST

A API disponibiliza os dados da camada Gold 
através dos seguintes endpoints:

| Método | Endpoint | Descrição |
|---|---|---|
| GET | /terceirizados | Listagem paginada |
| GET | /terceirizados/{id_terceirizado} | Consulta individual |
| POST | /admin/refresh | Atualização da Gold e limpeza do cache |

### Paginação

Exemplo de consulta:

```http
GET /terceirizados?page=1&page_size=10
```

Parâmetros:

- page: número da página;
- page_size: quantidade de registros por página, 
  limitada a 100.

A listagem retorna o identificador do registro, 
a sigla do órgão superior, o CNPJ e o CPF.

A consulta individual retorna os 24 atributos 
disponíveis na Gold.

### Cache

O cache foi implementado utilizando TTLCache 
da biblioteca Cachetools.

Configurações:

- Tempo de expiração: 300 segundos;
- Capacidade máxima: 200 entradas;
- Invalidação após atualização da camada Gold.

O objetivo é reduzir consultas repetidas ao DuckDB 
e melhorar o tempo de resposta da API.

## Observabilidade

A API é instrumentada utilizando OpenTelemetry, 
com exportação de traces para o Jaeger.

São monitoradas operações como:

- Consultas ao DuckDB;
- Contagem de registros;
- Acesso ao cache;
- Cache hit e cache miss;
- Download da Gold;
- Substituição do banco local;
- Atualização e invalidação do cache.

A instrumentação permite identificar gargalos 
e analisar o comportamento das requisições.

## Instalação e execução

### Pré-requisitos

- Git;
- Docker Desktop com Docker Compose;
- Conexão com a internet;
- Python 3.12+ e uv para execução local e testes.

### 1. Clonar o repositório

```bash
git clone https://github.com/Th1agoFarias/pipeline-terceirizados-cgu.git
cd pipeline-terceirizados-cgu
```

### 2. Configurar as variáveis de ambiente

No Windows CMD:

```cmd
copy .env.example .env
```

Edite o arquivo .env e configure as credenciais 
locais do armazenamento de objetos.

### 3. Construir as imagens

```bash
docker compose config --quiet
docker compose build prefect-server api
```

### 4. Iniciar os serviços do pipeline

```bash
docker compose up -d rustfs prefect-server prefect-runner
```

Verifique o estado dos serviços:

```bash
docker compose ps
```

### 5. Executar o pipeline

Com o runner ativo e sem outra execução em andamento:

```bash
docker compose exec prefect-runner prefect deployment run "pipeline-terceirizados/terceirizados-quadrimestral"
```

Acompanhe a execução:

```bash
docker compose logs -f prefect-runner
```

Confirme que o flow principal terminou com 
estado Completed e que a Gold foi publicada.

### 6. Iniciar a API

```bash
docker compose up -d api
```

A API deve ser iniciada após a primeira publicação 
bem-sucedida da Gold.

### Serviços disponíveis

| Serviço | Endereço |
|---|---|
| Swagger | http://localhost:8001/docs |
| Prefect | http://localhost:4301 |
| RustFS | http://localhost:9001 |
| Jaeger | http://localhost:16686 |

### Atualizar os dados da API

Após uma nova publicação da Gold:

```bash
curl -X POST http://localhost:8001/admin/refresh
```

A atualização também pode ser realizada 
através do Swagger.

### Encerrar os serviços

```bash
docker compose stop
```

Os volumes persistentes são preservados.

## Agendamento

O pipeline possui um deployment configurado 
através do Prefect serve(), sem a necessidade 
de Work Pool ou Worker.

```text
0 0 1 1,5,9 *
```

A execução está programada para meia-noite 
do primeiro dia de janeiro, maio e setembro, 
no fuso America/Sao_Paulo.

O limite de concorrência do deployment é 1.

Consulte [DEPLOYMENT.md](DEPLOYMENT.md) para obter 
as instruções operacionais completas.

## Testes automatizados

Para instalar as dependências locais:

```bash
uv sync --locked
```

Execute os testes da API:

```bash
uv run python -m pytest tests/test_api.py -v
```

Os testes abrangem:

- Validação de parâmetros;
- Paginação;
- Consulta por identificador;
- Registros inexistentes;
- Reutilização do cache;
- Invalidação do cache após atualização.

As dependências externas são simuladas com mocks.

## Documentação dbt

As fontes e os modelos estão documentados nos arquivos:

- dbt/models/sources.yml
- dbt/models/schema.yml

A documentação contempla as descrições, 
os tipos de dados e os testes de qualidade.

Validação da estrutura:

```bash
uv run dbt parse --project-dir dbt --profiles-dir dbt
```

Listagem dos testes:

```bash
uv run dbt ls --project-dir dbt --profiles-dir dbt --resource-type test
```

A documentação interativa pode ser gerada com 
dbt docs generate, utilizando os bancos DuckDB 
já materializados.

## Resultados

Resultados observados durante o desenvolvimento:

| Indicador | Resultado |
|---|---|
| Registros processados na base histórica | 1.819.287 |
| Períodos históricos | 24 |
| Intervalo histórico | 2019 a 2026 |
| Colunas na Bronze | 23 |
| Colunas na Silver e Gold | 24 |
| Testes dbt aprovados | 11 |
| Testes da API aprovados | 10 |
| Execução validada pelo deployment | 3min 11s |

### Desempenho

Após ajustes de paralelismo e redução da quantidade 
de containers concorrentes, foram observados 
os seguintes tempos de execução:

| Execução | Tempo |
|---|---|
| Antes dos ajustes | 30min 49s |
| Após os ajustes | 3min 11s |

Nas duas execuções, os arquivos históricos da Raw 
já estavam disponíveis no armazenamento.

Em uma medição pontual realizada no Jaeger, 
uma consulta apresentou redução de aproximadamente 
425 ms para 3 ms após utilização do cache.

Esses valores representam observações do ambiente 
local e não constituem um benchmark controlado.

## Limitações e decisões técnicas

- A ingestão Raw é incremental por período, 
  enquanto as demais camadas são reconstruídas.
- O agendamento depende da disponibilidade 
  do computador e do runner.
- Publicações atrasadas da CGU podem exigir 
  uma execução manual.
- O cache é mantido na memória do processo da API.
- A atualização da API após a publicação 
  da Gold é realizada manualmente.
- A API é destinada à execução local e não possui 
  autenticação para exposição pública.
- O processamento utiliza DuckDB, priorizando 
  simplicidade operacional e execução local.

## Referências

- [Desafio de Engenharia de Dados — IPLANRIO](https://github.com/prefeitura-rio/iplanrio-desafio-data-eng)
- [CGU — Dados Abertos](https://www.gov.br/cgu/pt-br/acesso-a-informacao/dados-abertos/arquivos/terceirizados)
- [Prefect](https://docs.prefect.io/)
- [DuckDB](https://duckdb.org/docs/)
- [dbt](https://docs.getdbt.com/)
- [FastAPI](https://fastapi.tiangolo.com/)

## Autor

Desenvolvido por Thiago Farias.

Projeto de portfólio em Engenharia de Dados.
