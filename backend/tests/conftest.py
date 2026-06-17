"""Configuracao dos testes: banco temporario isolado, sem backup/seed."""
from __future__ import annotations

import os
import tempfile

# IMPORTANTE: configurar o ambiente ANTES de importar o app (engine le no import).
_TMP = tempfile.mkdtemp(prefix="cantina_test_")
os.environ["CANTINA_DATA_DIR"] = _TMP
os.environ["CANTINA_BACKUP_INTERVAL"] = "0"
os.environ["CANTINA_SEED"] = "0"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def operator(client):
    """Operador padrao usado nas operacoes (operator_id agora e obrigatorio)."""
    r = client.post("/operators", json={"name": "Adm Teste"})
    assert r.status_code == 201, r.text
    return r.json()["id"]


# --------- helpers de criacao usados pelos testes ---------
@pytest.fixture
def make_camper(client, operator):
    def _make(name="Acampante", balance_cents=0, room="Quarto 1", responsible="Pai/Mae"):
        body = {"type": "camper", "name": name, "room": room,
                "responsible": responsible, "initial_balance_cents": balance_cents}
        if balance_cents > 0:
            body["operator_id"] = operator
        r = client.post("/people", json=body)
        assert r.status_code == 201, r.text
        return r.json()

    return _make


@pytest.fixture
def make_staff(client):
    def _make(name="Equipe"):
        r = client.post("/people", json={"type": "staff", "name": name})
        assert r.status_code == 201, r.text
        return r.json()

    return _make


@pytest.fixture
def make_snack(client):
    def _make(name="Coxinha", price_cents=500):
        r = client.post("/snacks", json={"name": name, "price_cents": price_cents})
        assert r.status_code == 201, r.text
        return r.json()

    return _make


@pytest.fixture
def post_sale(client, operator):
    """Posta uma venda ja injetando o operator_id obrigatorio."""
    def _post(items, allocations, **extra):
        body = {"items": items, "allocations": allocations, "operator_id": operator}
        body.update(extra)
        return client.post("/sales", json=body)

    return _post


@pytest.fixture
def add_credit(client, operator):
    def _credit(person_id, amount_cents, **extra):
        body = {"amount_cents": amount_cents, "operator_id": operator}
        body.update(extra)
        return client.post(f"/people/{person_id}/credit", json=body)

    return _credit


@pytest.fixture
def reverse_sale(client, operator):
    def _reverse(sale_id, **extra):
        body = {"operator_id": operator}
        body.update(extra)
        return client.post(f"/sales/{sale_id}/reverse", json=body)

    return _reverse
