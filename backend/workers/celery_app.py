"""
Celery Application Configuration

This module configures Celery with Redis as the broker and result backend.
All background tasks are defined here.
"""

from celery import Celery
from backend.config import get_settings

settings = get_settings()

# Create Celery app
celery_app = Celery(
    "video_editor",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["backend.workers.tasks"]
)

# Celery configuration
celery_app.conf.update(
    # Task settings
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    
    # Task execution
    task_always_eager=False,  # Set to True for synchronous execution (testing)
    task_store_eager_result=True,
    
    # Result backend
    result_expires=3600,  # Results expire after 1 hour
    result_extended=True,
    
    # Worker settings
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
    
    # Task routing
    task_routes={
        "workers.tasks.generate_visual": {"queue": "visual"},
        "workers.tasks.generate_voice": {"queue": "voice"},
        "workers.tasks.render_scene_video": {"queue": "video"},
    },
    
    # Task annotations
    task_annotations={
        "workers.tasks.generate_visual": {
            "rate_limit": "10/m",
            "time_limit": 300,  # 5 minutes
        },
        "workers.tasks.generate_voice": {
            "rate_limit": "20/m",
            "time_limit": 60,  # 1 minute
        },
        "workers.tasks.render_scene_video": {
            "rate_limit": "5/m",
            "time_limit": 600,  # 10 minutes
        },
    }
)

# Optional: Configure beat schedule for periodic tasks
celery_app.conf.beat_schedule = {
    "cleanup-old-jobs": {
        "task": "workers.tasks.cleanup_old_jobs",
        "schedule": 3600.0,  # Run every hour
    },
}
