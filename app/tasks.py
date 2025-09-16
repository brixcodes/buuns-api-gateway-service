from celery import Celery
from app.settings import settings

def build_redis_url():
    host = settings.REDIS_HOST
    port = settings.REDIS_PORT
    db = settings.REDIS_DB
    pwd = settings.REDIS_PASSWORD
    if pwd:
        return f"redis://:{pwd}@{host}:{port}/{db}"
    return f"redis://{host}:{port}/{db}"

celery_app = Celery(
    'service_tasks',
    broker=build_redis_url(),
    backend=build_redis_url()
)
