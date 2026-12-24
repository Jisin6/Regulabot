"""Postgres connection pool with pgvector support."""
import logging
from contextlib import contextmanager
from typing import Iterator

import psycopg
from pgvector.psycopg import register_vector
from psycopg_pool import ConnectionPool

from app.config import settings

logger = logging.getLogger(__name__)


def _configure(conn: psycopg.Connection) -> None:
    # Lets us pass Python lists/numpy arrays as `vector` values in queries.
    register_vector(conn)


pool = ConnectionPool(
    settings.database_url,
    min_size=1,
    max_size=5,
    configure=_configure,
    # Test a connection before handing it out: a serverless DB (Neon) suspends when
    # idle, and the pool would otherwise reuse a dead connection and fail once.
    check=ConnectionPool.check_connection,
    kwargs={"connect_timeout": 15},
    open=False,
)


def open_pool() -> None:
    if pool.closed:
        pool.open()
        pool.wait()


@contextmanager
def get_conn() -> Iterator[psycopg.Connection]:
    """Borrow a connection; it is committed on success and returned to the pool."""
    open_pool()
    with pool.connection() as conn:
        yield conn


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with get_conn() as conn:
        one = conn.execute("SELECT 1").fetchone()
        tables = conn.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'public' ORDER BY 1"
        ).fetchall()
    print("SELECT 1 ->", one)
    print("tables:", [t[0] for t in tables])
