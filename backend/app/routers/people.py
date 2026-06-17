"""Endpoints de pessoas (acampantes e equipe), credito e historico."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from .. import models, schemas, services
from ..database import get_db

router = APIRouter(prefix="/people", tags=["people"])


@router.get("", response_model=list[schemas.PersonOut])
def list_people(
    type: schemas.PersonType | None = None,
    search: str | None = Query(default=None, description="Filtra por nome ou quarto"),
    active: bool = True,
    db: Session = Depends(get_db),
):
    stmt = select(models.Person)
    if active:
        stmt = stmt.where(models.Person.active.is_(True))
    if type:
        stmt = stmt.where(models.Person.type == type)
    if search:
        like = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(models.Person.name.ilike(like), models.Person.room.ilike(like))
        )
    stmt = stmt.order_by(models.Person.name)
    return list(db.scalars(stmt))


@router.post("", response_model=schemas.PersonOut, status_code=201)
def create_person(data: schemas.PersonCreate, db: Session = Depends(get_db)):
    try:
        return services.create_person(db, data)
    except services.BusinessError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.get("/{person_id}", response_model=schemas.PersonOut)
def get_person(person_id: int, db: Session = Depends(get_db)):
    person = db.get(models.Person, person_id)
    if person is None:
        raise HTTPException(status_code=404, detail="Pessoa nao encontrada.")
    return person


@router.patch("/{person_id}", response_model=schemas.PersonOut)
def update_person(
    person_id: int, data: schemas.PersonUpdate, db: Session = Depends(get_db)
):
    try:
        return services.update_person(db, person_id, data)
    except services.BusinessError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.patch("/{person_id}/disposition", response_model=schemas.PersonOut)
def set_disposition(
    person_id: int, data: schemas.DispositionUpdate, db: Session = Depends(get_db)
):
    try:
        return services.set_disposition(db, person_id, data.final_disposition)
    except services.BusinessError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.post("/{person_id}/credit", response_model=schemas.TransactionOut, status_code=201)
def add_credit(
    person_id: int, data: schemas.CreditCreate, db: Session = Depends(get_db)
):
    try:
        return services.add_credit(db, person_id, data)
    except services.BusinessError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.get("/{person_id}/statement", response_model=schemas.PersonStatement)
def person_statement(person_id: int, db: Session = Depends(get_db)):
    """Extrato completo: saldo inicial, saldo atual, totais e historico.

    Alimenta a tela 'clica no acampante/equipe -> ve tudo'.
    """
    try:
        return services.person_statement(db, person_id)
    except services.BusinessError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.get("/{person_id}/transactions", response_model=list[schemas.TransactionOut])
def person_transactions(person_id: int, db: Session = Depends(get_db)):
    if db.get(models.Person, person_id) is None:
        raise HTTPException(status_code=404, detail="Pessoa nao encontrada.")
    stmt = (
        select(models.Transaction)
        .where(models.Transaction.person_id == person_id)
        .order_by(models.Transaction.created_at.desc(), models.Transaction.id.desc())
    )
    return list(db.scalars(stmt))
