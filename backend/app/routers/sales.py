"""Endpoints de vendas (individual e conjunta) e estornos."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas, services
from ..database import get_db

router = APIRouter(prefix="/sales", tags=["sales"])


@router.post("", response_model=schemas.SaleOut, status_code=201)
def create_sale(data: schemas.SaleCreate, db: Session = Depends(get_db)):
    try:
        return services.create_sale(db, data)
    except services.BusinessError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.get("", response_model=list[schemas.SaleOut])
def list_sales(
    limit: int = Query(default=50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    stmt = select(models.Sale).order_by(models.Sale.created_at.desc(), models.Sale.id.desc()).limit(limit)
    return list(db.scalars(stmt))


@router.get("/{sale_id}", response_model=schemas.SaleOut)
def get_sale(sale_id: int, db: Session = Depends(get_db)):
    sale = db.get(models.Sale, sale_id)
    if sale is None:
        raise HTTPException(status_code=404, detail="Venda nao encontrada.")
    return sale


@router.get("/{sale_id}/allocations", response_model=list[schemas.SaleAllocationOut])
def sale_allocations(sale_id: int, db: Session = Depends(get_db)):
    """Quanto cada participante pagou nesta venda (parcelas da compra conjunta)."""
    if db.get(models.Sale, sale_id) is None:
        raise HTTPException(status_code=404, detail="Venda nao encontrada.")
    rows = db.execute(
        select(models.Transaction, models.Person.name)
        .join(models.Person, models.Person.id == models.Transaction.person_id)
        .where(
            models.Transaction.sale_id == sale_id,
            models.Transaction.type == models.TX_PURCHASE,
        )
    ).all()
    return [
        schemas.SaleAllocationOut(
            person_id=tx.person_id, person_name=name, amount_cents=-tx.amount_cents
        )
        for tx, name in rows
    ]


@router.post("/{sale_id}/reverse", response_model=schemas.SaleOut, status_code=201)
def reverse_sale(
    sale_id: int, data: schemas.ReverseRequest, db: Session = Depends(get_db)
):
    try:
        return services.reverse_sale(db, sale_id, data)
    except services.BusinessError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)
