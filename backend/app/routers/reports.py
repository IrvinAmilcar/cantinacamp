"""Endpoints de relatorios e administracao (auditoria, backup)."""
from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import reports, schemas, services
from ..backup import make_backup
from ..database import get_db

router = APIRouter(tags=["reports"])


@router.get("/reports/dashboard", response_model=schemas.DashboardOut)
def dashboard(db: Session = Depends(get_db)):
    return reports.dashboard(db)


@router.get("/reports/daily")
def daily(day: date | None = None, db: Session = Depends(get_db)):
    return reports.daily(db, day or date.today())


@router.get("/reports/closing", response_model=schemas.ClosingReportOut)
def closing(db: Session = Depends(get_db)):
    return reports.closing(db)


@router.get("/admin/audit", response_model=schemas.AuditOut)
def audit(db: Session = Depends(get_db)):
    """Recalcula o saldo de todos a partir do historico e aponta divergencias."""
    return services.audit_balances(db)


@router.post("/admin/recompute/{person_id}", response_model=schemas.PersonOut)
def recompute(person_id: int, db: Session = Depends(get_db)):
    try:
        return services.recompute_balance(db, person_id)
    except services.BusinessError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.post("/admin/backup")
def backup_now():
    """Dispara um backup manual do banco."""
    path = make_backup()
    if path is None:
        raise HTTPException(status_code=400, detail="Banco ainda nao existe.")
    return {"backup": path.name}
