# Deployment Prefect

O [deployment](pipelines/deploy.py) executa o flow existente com `serve()`, sem
Worker ou Work Pool. Segue a abordagem do
[Baldros](https://github.com/Baldros/iplanrio-desafio-data-eng/blob/HEAD/pipeline/deploy.py).

Agenda: `0 0 1 1,5,9 *`, meia-noite em `America/Sao_Paulo` no primeiro dia
de janeiro, maio e setembro. O runner precisa permanecer ativo; Docker Desktop
e o computador também precisam estar ligados para executar no horário previsto.
`pause_on_shutdown=False` mantém a agenda ativa durante reinícios; execuções
pendentes podem ser retomadas após a volta do runner.

`limit=1` limita o runner e `global_limit=1` limita o deployment, inclusive
disparos manuais pelo deployment. Não execute o serviço batch `pipeline` ou
o módulo `pipelines.flows` simultaneamente: essas entradas não compartilham
o limite do deployment e usam os mesmos bancos DuckDB.

## Windows CMD

Na raiz do projeto, com o `.env` existente configurado:

```bat
docker compose config --quiet
docker compose build prefect-server
docker compose up -d rustfs prefect-server prefect-runner
docker compose logs --tail 80 prefect-runner
docker compose exec prefect-runner prefect deployment inspect "pipeline-terceirizados/terceirizados-quadrimestral"
```

O runner reutiliza a imagem `terceirizados-pipeline:local`, o volume
`pipeline_data` e os endereços internos `http://prefect-server:4200/api`
e `http://rustfs:9000`. Alterações no código exigem reconstruir a imagem
e recriar o runner. Não use `docker compose down -v`, pois remove volumes.

Abra http://localhost:4301, entre em Deployments e selecione
`terceirizados-quadrimestral`. Confirme agenda ativa, cron, timezone e limite 1.
A interface pode exibir os horários no fuso escolhido pelo navegador.

Disparo manual (executa e publica dados reais):

```bat
docker compose exec prefect-runner prefect deployment run "pipeline-terceirizados/terceirizados-quadrimestral"
docker compose logs -f prefect-runner
```

Também é possível usar Run na página do deployment. Aguarde o estado Completed
do flow principal e confirme o sucesso da publicação da Gold antes do refresh.

## Atualização da API

No Swagger http://localhost:8001/docs, execute `POST /admin/refresh` por
Try it out / Execute. Espere HTTP 200 e a mensagem de atualização concluída.
Depois execute uma consulta GET disponível no Swagger e confira os dados
do período publicado. A atualização carrega a Gold do RustFS e limpa o cache;
o refresh não é chamado automaticamente pelo deployment.

Equivalente no CMD:

```bat
curl -X POST http://localhost:8001/admin/refresh
```

API, RustFS, Jaeger e OpenTelemetry mantêm suas configurações existentes.
