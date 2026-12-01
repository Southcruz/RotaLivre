import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA = Path(__file__).with_name("001_initial.sql")


def database_engine():
    if os.getenv("DATABASE_URL"):
        return "postgresql"
    if os.getenv("APP_ENV") == "production" or os.getenv("RENDER") == "true":
        raise RuntimeError("Configure DATABASE_URL antes de iniciar em produção.")
    return "sqlite"


@contextmanager
def database():
    url = os.getenv("DATABASE_URL")
    if database_engine() == "postgresql":
        import psycopg
        from psycopg.rows import dict_row
        conn = psycopg.connect(url, row_factory=dict_row)
    else:
        conn = sqlite3.connect(os.getenv("SQLITE_PATH", "rota.db"), timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
    def query(sql, args=()):
        return conn.execute(sql.replace("?", "%s") if url else sql, args)
    try:
        yield query
        conn.commit()
    finally:
        conn.close()


def migrate():
    with database() as query:
        for statement in SCHEMA.read_text().split(";"):
            if statement.strip():
                query(statement)
