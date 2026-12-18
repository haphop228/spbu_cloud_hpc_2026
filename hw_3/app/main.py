import socket
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from sqlalchemy import create_engine, select, text
from sqlalchemy.exc import SQLAlchemyError

from .calculator import Calculation, display
from .database import database_url, history, metadata


def create_app(url: str | None = None) -> FastAPI:
    engine = create_engine(url or database_url(), pool_pre_ping=True)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        try:
            with engine.begin() as conn:
                # Serialize the first schema creation across simultaneously starting Pods.
                if conn.dialect.name == "postgresql":
                    conn.execute(text("SELECT pg_advisory_xact_lock(26307)"))
                metadata.create_all(conn)
            yield
        finally:
            engine.dispose()

    api = FastAPI(title="CloudCalc", lifespan=lifespan)
    pod = socket.gethostname()

    @api.get("/healthz")
    def health():
        return {"status": "ok", "pod": pod}

    @api.get("/readyz")
    def ready():
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1 FROM calculations LIMIT 1"))
        except SQLAlchemyError:
            raise HTTPException(503, "Хранилище недоступно.") from None
        return health()

    @api.post("/api/calculations", status_code=201)
    def calculate(data: Calculation):
        try:
            result = data.calculate()
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

        statement = history.insert().values(
            a=display(data.a),
            b=display(data.b),
            op=data.op,
            result=display(result),
            pod=pod,
        )
        with engine.begin() as conn:
            return dict(conn.execute(statement.returning(history)).mappings().one())

    @api.get("/api/calculations")
    def recent(limit: Annotated[int, Query(ge=1, le=100)] = 20):
        statement = select(history).order_by(history.c.id.desc()).limit(limit)
        with engine.connect() as conn:
            return [dict(row) for row in conn.execute(statement).mappings()]

    return api


app = create_app()
