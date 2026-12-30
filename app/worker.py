from redis import Redis
from rq import Queue, Worker

from app.config import settings

if __name__ == "__main__":
    connection = Redis.from_url(settings.redis_url)
    worker = Worker([Queue("ocr", connection=connection)], connection=connection)
    worker.work(with_scheduler=False)
