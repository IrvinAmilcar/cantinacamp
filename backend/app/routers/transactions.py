"""Endpoints de transacoes avulsas (estorno de deposito)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from sqlalchemy.orm import Session

from .. import schemas, services
from ..database import get_db

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.post("/{transaction_id}/reverse", response_model=schemas.TransactionOut, status_code=201)
def reverse_deposit(
    transaction_id: int, data: schemas.ReverseRequest, db: Session = Depends(get_db)
):
    """Estorna um deposito lancado por engano.

    Para acampante, se o dinheiro ja foi gasto o estorno deixaria o saldo
    negativo e e bloqueado (regra do piso).
    """
    try:
        return services.reverse_deposit(db, transaction_id, data)
    except services.BusinessError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)
