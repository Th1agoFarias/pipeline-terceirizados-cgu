from prefect.schedules import Cron

from pipelines.flows import terceirizados_pipeline


if __name__ == "__main__":
    terceirizados_pipeline.serve(
        name="terceirizados-quadrimestral",
        schedule=Cron("0 0 1 1,5,9 *", timezone="America/Sao_Paulo"),
        limit=1,
        global_limit=1,
        pause_on_shutdown=False,
    )
