"""Dados de exemplo para desenvolvimento/demo (so roda se o banco estiver vazio)."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import models, schemas, services


def seed_if_empty(db: Session) -> bool:
    count = db.scalar(select(func.count()).select_from(models.Person)) or 0
    if count > 0:
        return False

    op = models.Operator(name="Responsavel Cantina")
    db.add(op)
    db.flush()
    op_id = op.id

    for name, price in [
        ("Coxinha", 500),
        ("Refrigerante Lata", 450),
        ("Bolo de Chocolate", 600),
        ("Picole de Fruta", 300),
        ("Salgadinho Chips", 400),
    ]:
        db.add(models.Snack(name=name, price_cents=price))
    db.commit()

    # Acampantes (pre-pagos)
    services.create_person(
        db, schemas.PersonCreate(type="camper", name="Joao Silva", room="Quarto 1 - Leoes",
                                 responsible="Carlos Silva", initial_balance_cents=1500,
                                 operator_id=op_id)
    )
    services.create_person(
        db, schemas.PersonCreate(type="camper", name="Maria Souza", room="Quarto 2 - Aguias",
                                 responsible="Ana Souza", initial_balance_cents=5000,
                                 operator_id=op_id)
    )
    services.create_person(
        db, schemas.PersonCreate(type="camper", name="Pedro Santos", room="Quarto 1 - Leoes",
                                 responsible="Roberto Santos", initial_balance_cents=100,
                                 operator_id=op_id)
    )
    # Equipe (saldo zero, pode ficar negativo)
    services.create_person(
        db, schemas.PersonCreate(type="staff", name="Tio Marcos (Cozinha)")
    )
    return True
