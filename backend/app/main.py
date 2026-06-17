"""Aplicacao FastAPI do CantinaCamp."""
from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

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


# Serve o frontend buildado (frontend/dist), se existir. Assim um unico servidor
# (porta 8000) entrega API + interface, e os outros quiosques so abrem a URL.
# Deve ser o ULTIMO mount (catch-all "/"), para nao engolir as rotas da API.
_DIST = Path(config.BASE_DIR).parent / "frontend" / "dist"
if _DIST.is_dir():
    app.mount("/", StaticFiles(directory=str(_DIST), html=True), name="frontend")
