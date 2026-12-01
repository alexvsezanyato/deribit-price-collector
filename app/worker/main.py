"""Entrypoint for the Celery CLI.

The Celery CLI (`celery -A ...`) can only discover an already-built application object,
so this module is the single composition point that builds it from the environment:

    celery -A app.worker.main worker --loglevel=INFO
    celery -A app.worker.main beat --loglevel=INFO

Nothing else in the codebase imports this module.
"""

from app.config import Settings
from app.worker.celery_app import create_celery_app

app = create_celery_app(Settings())
