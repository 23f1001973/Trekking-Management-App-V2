import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()  # reads .env in the project root into environment variables


class Config:
    # Used to sign JWTs. Falls back to a dev-only default so the app
    # doesn't crash if .env is missing, but you should always set a real
    # one in .env — see .env.example.
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-fallback-secret-change-me')

    JWT_EXPIRATION = timedelta(hours=int(os.environ.get('JWT_EXPIRATION_HOURS', 24)))

    # Redis-backed cache. Uses DB 2, separate from Celery's broker
    # (DB 0) and result backend (DB 1) set in celery_config.py — each
    # on its own Redis logical database so their keys never collide.
    CACHE_TYPE = 'RedisCache'
    CACHE_REDIS_HOST = os.environ.get('REDIS_HOST', 'localhost')
    CACHE_REDIS_PORT = int(os.environ.get('REDIS_PORT', 6379))
    CACHE_REDIS_DB = 2
    CACHE_DEFAULT_TIMEOUT = 60  # seconds — safety-net expiry, see cache.py usage