import os

from sqlalchemy import URL, Column, DateTime, Integer, MetaData, String, Table, func

metadata = MetaData()
# Store canonical decimal strings to preserve the value on both SQLite and PostgreSQL.
history = Table(
    "calculations",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("a", String, nullable=False),
    Column("b", String, nullable=False),
    Column("op", String, nullable=False),
    Column("result", String, nullable=False),
    Column("pod", String, nullable=False),
    Column(
        "created_at", DateTime(timezone=True), server_default=func.now(), nullable=False
    ),
)


def database_url() -> URL:
    return URL.create(
        "postgresql+psycopg",
        username=os.getenv("POSTGRES_USER", "cloudcalc"),
        password=os.getenv("POSTGRES_PASSWORD"),
        host=os.getenv("POSTGRES_HOST", "db"),
        database=os.getenv("POSTGRES_DB", "cloudcalc"),
        query={"connect_timeout": "3"},
    )
