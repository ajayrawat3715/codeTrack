"""Celery application and Beat daily schedule configuration."""

from __future__ import annotations

import os

from celery import Celery
from celery.schedules import crontab

broker_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "codetrack",
    broker=broker_url,
    backend=broker_url,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    timezone="UTC",
    enable_utc=True,
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    beat_schedule={
        "daily-refresh-verified-accounts": {
            "task": "codetrack.sync_all_verified_accounts",
            "schedule": crontab(hour=2, minute=0),
        },
        "hourly-midnight-recurring-tasks": {
            "task": "codetrack.generate_recurring_daily_tasks",
            "schedule": crontab(minute=5),
        },
        "refresh-upcoming-contests": {
            "task": "codetrack.refresh_upcoming_contests",
            "schedule": crontab(hour="*/6", minute=15),
        },
        "weekly-goal-reminders": {
            "task": "codetrack.send_goal_reminders",
            "schedule": crontab(day_of_week="sun", hour=18, minute=0),
        },
        "dispatch-contest-reminders": {
            "task": "codetrack.dispatch_contest_reminders",
            "schedule": crontab(minute="*/5"),
        },
    },
)
