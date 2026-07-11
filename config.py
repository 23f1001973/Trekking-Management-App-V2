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