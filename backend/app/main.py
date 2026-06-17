"""Aplicacao FastAPI do CantinaCamp."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import config
from .backup import BackupScheduler
from .database import Base, SessionLocal, engine
from .routers import (
    operators,
    people,
    reports,
    sales,
    setup,
    snacks,
    transactions,
)

_scheduler = BackupScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Cria as tabelas (idempotente). Para evoluir o schema depois, dá pra trocar
    # por Alembic; no v1 isto basta.
    Base.metadata.create_all(bind=engine)

    if config.SEED_ON_EMPTY:
        from .seed import seed_if_empty

        with SessionLocal() as db:
            seed_if_empty(db)

    _scheduler.start()
    try:
        yield
    finally:
        _scheduler.stop()


app = FastAPI(title="CantinaCamp API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(setup.router)
app.include_router(people.router)
app.include_router(snacks.router)
app.include_router(operators.router)
app.include_router(sales.router)
app.include_router(transactions.router)
app.include_router(reports.router)


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok", "service": "cantinacamp", "version": "1.0.0"}
