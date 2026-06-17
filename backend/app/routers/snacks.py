"""Endpoints do cardapio (lanches)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/snacks", tags=["snacks"])


@router.get("", response_model=list[schemas.SnackOut])
def list_snacks(active: bool = True, db: Session = Depends(get_db)):
    stmt = select(models.Snack)
    if active:
        stmt = stmt.where(models.Snack.active.is_(True))
    return list(db.scalars(stmt.order_by(models.Snack.name)))


@router.post("", response_model=schemas.SnackOut, status_code=201)
def create_snack(data: schemas.SnackCreate, db: Session = Depends(get_db)):
    snack = models.Snack(name=data.name.strip(), price_cents=data.price_cents)
    db.add(snack)
    db.commit()
    db.refresh(snack)
    return snack


@router.patch("/{snack_id}", response_model=schemas.SnackOut)
def update_snack(snack_id: int, data: schemas.SnackUpdate, db: Session = Depends(get_db)):
    snack = db.get(models.Snack, snack_id)
    if snack is None:
        raise HTTPException(status_code=404, detail="Lanche nao encontrado.")
    if data.name is not None:
        snack.name = data.name.strip()
    if data.price_cents is not None:
        snack.price_cents = data.price_cents
    if data.active is not None:
        snack.active = data.active
    db.commit()
    db.refresh(snack)
    return snack


@router.delete("/{snack_id}", status_code=204)
def deactivate_snack(snack_id: int, db: Session = Depends(get_db)):
    """Desativa (soft delete). Nao apagamos para preservar o historico de vendas."""
    snack = db.get(models.Snack, snack_id)
    if snack is None:
        raise HTTPException(status_code=404, detail="Lanche nao encontrado.")
    snack.active = False
    db.commit()
