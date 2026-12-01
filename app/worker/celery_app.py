from celery import Celery

from app.config import Settings
from app.worker.tasks import COLLECT_PRICES_TASK_NAME, register_tasks


def create_celery_app(settings: Settings) -> Celery:
    celery_app = Celery("deribit_price_collector", broker=settings.celery_broker_url)
    celery_app.conf.update(
        task_ignore_result=True,
        task_acks_late=True,
        worker_prefetch_multiplier=1,
        timezone="UTC",
        beat_schedule={
            "collect-index-prices": {
                "task": COLLECT_PRICES_TASK_NAME,
                "schedule": settings.collect_interval_seconds,
                "options": {"expires": settings.collect_interval_seconds},
            },
        },
    )
    register_tasks(celery_app, settings)
    return celery_app
