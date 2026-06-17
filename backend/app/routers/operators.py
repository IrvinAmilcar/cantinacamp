"""Endpoints de operadores (atendentes do caixa)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/operators", tags=["operators"])


@router.get("", response_model=list[schemas.OperatorOut])
def list_operators(active: bool = True, db: Session = Depends(get_db)):
    stmt = select(models.Operator)
    if active:
        stmt = stmt.where(models.Operator.active.is_(True))
    return list(db.scalars(stmt.order_by(models.Operator.name)))


@router.post("", response_model=schemas.OperatorOut, status_code=201)
def create_operator(data: schemas.OperatorCreate, db: Session = Depends(get_db)):
    op = models.Operator(name=data.name.strip())
    db.add(op)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Ja existe um operador com esse nome.")
    db.refresh(op)
    return op


@router.delete("/{operator_id}", status_code=204)
def deactivate_operator(operator_id: int, db: Session = Depends(get_db)):
    op = db.get(models.Operator, operator_id)
    if op is None:
        raise HTTPException(status_code=404, detail="Operador nao encontrado.")
    op.active = False
    db.commit()
