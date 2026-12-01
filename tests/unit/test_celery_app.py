from app.config import Settings
from app.worker.celery_app import create_celery_app
from app.worker.tasks import COLLECT_PRICES_TASK_NAME


def test_registers_collect_task_and_schedules_it() -> None:
    celery_app = create_celery_app(Settings(collect_interval_seconds=60))

    assert COLLECT_PRICES_TASK_NAME in celery_app.tasks
    schedule = celery_app.conf.beat_schedule["collect-index-prices"]
    assert schedule["task"] == COLLECT_PRICES_TASK_NAME
    assert schedule["schedule"] == 60
