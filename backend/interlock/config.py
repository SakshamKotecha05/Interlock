import os

DEFAULT_DATABASE_URL = "sqlite+pysqlite:///interlock.db"


def get_database_url() -> str:
    database_url = os.getenv("INTERLOCK_DATABASE_URL", DEFAULT_DATABASE_URL)
    if database_url.startswith("postgres://"):
        return database_url.replace("postgres://", "postgresql+psycopg://", 1)
    if database_url.startswith("postgresql://"):
        return database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return database_url
