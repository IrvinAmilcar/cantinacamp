"""Endpoint de bootstrap: ajuda o frontend a decidir a tela de abertura."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db

router = APIRouter(tags=["setup"])


def _count(db: Session, model, *where) -> int:
    return int(db.scalar(select(func.count()).select_from(model).where(*where)) or 0)


@router.get("/setup", response_model=schemas.SetupStatus)
def setup_status(db: Session = Depends(get_db)):
    operators = _count(db, models.Operator, models.Operator.active.is_(True))
    return schemas.SetupStatus(
        needs_setup=operators == 0,
        operators=operators,
        campers=_count(
            db, models.Person,
            models.Person.type == models.PERSON_CAMPER, models.Person.active.is_(True),
        ),
        staff=_count(
            db, models.Person,
            models.Person.type == models.PERSON_STAFF, models.Person.active.is_(True),
        ),
        snacks=_count(db, models.Snack, models.Snack.active.is_(True)),
    )
