"""Relatorios: dashboard, fechamento do dia e encerramento do acampamento.

Importante: ao somar compras / ranking de lanches, excluimos vendas que foram
estornadas e as proprias vendas-estorno, para os numeros refletirem o que de
fato foi consumido.
"""
from __future__ import annotations

from datetime import date, datetime, time

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import models, schemas


def _effective_sales_filter():
    """Vendas 'reais': nao foram estornadas e nao sao estornos."""
    return (
        models.Sale.reversed_by_sale_id.is_(None),
        models.Sale.reversal_of_sale_id.is_(None),
    )


def dashboard(db: Session) -> schemas.DashboardOut:
    # Total de creditos que entraram (depositos de acampantes).
    total_deposits = db.scalar(
        select(func.coalesce(func.sum(models.Transaction.amount_cents), 0))
        .join(models.Person, models.Person.id == models.Transaction.person_id)
        .where(
            models.Transaction.type == models.TX_DEPOSIT,
            models.Person.type == models.PERSON_CAMPER,
        )
    ) or 0

    # Total consumido (vendas reais).
    total_purchases = db.scalar(
        select(func.coalesce(func.sum(models.Sale.total_cents), 0)).where(
            *_effective_sales_filter()
        )
    ) or 0

    # Saldo retido nos cartoes dos acampantes (soma dos saldos >= 0).
    campers_retained = db.scalar(
        select(func.coalesce(func.sum(models.Person.balance_cents), 0)).where(
            models.Person.type == models.PERSON_CAMPER
        )
    ) or 0

    # Divida da equipe (saldos negativos -> reportado como positivo a pagar).
    staff_balance = db.scalar(
        select(func.coalesce(func.sum(models.Person.balance_cents), 0)).where(
            models.Person.type == models.PERSON_STAFF
        )
    ) or 0
    staff_debt = -staff_balance if staff_balance < 0 else 0

    camper_count = db.scalar(
        select(func.count()).select_from(models.Person).where(
            models.Person.type == models.PERSON_CAMPER, models.Person.active.is_(True)
        )
    ) or 0
    staff_count = db.scalar(
        select(func.count()).select_from(models.Person).where(
            models.Person.type == models.PERSON_STAFF, models.Person.active.is_(True)
        )
    ) or 0
    sales_count = db.scalar(
        select(func.count()).select_from(models.Sale).where(*_effective_sales_filter())
    ) or 0

    # Ranking de lanches (so vendas reais).
    rows = db.execute(
        select(
            models.SaleItem.snack_id,
            models.SaleItem.name_snapshot,
            func.sum(models.SaleItem.qty),
        )
        .join(models.Sale, models.Sale.id == models.SaleItem.sale_id)
        .where(*_effective_sales_filter())
        .group_by(models.SaleItem.snack_id, models.SaleItem.name_snapshot)
        .order_by(func.sum(models.SaleItem.qty).desc())
    ).all()
    top_snacks = [
        schemas.TopSnack(snack_id=r[0], name=r[1], qty=int(r[2])) for r in rows
    ]

    return schemas.DashboardOut(
        total_deposits_cents=int(total_deposits),
        total_purchases_cents=int(total_purchases),
        campers_retained_cents=int(campers_retained),
        staff_debt_cents=int(staff_debt),
        camper_count=int(camper_count),
        staff_count=int(staff_count),
        sales_count=int(sales_count),
        top_snacks=top_snacks,
    )


def daily(db: Session, day: date) -> dict:
    """Fechamento de um dia: creditos lancados, vendas e estornos do dia."""
    start = datetime.combine(day, time.min)
    end = datetime.combine(day, time.max)

    deposits = db.scalar(
        select(func.coalesce(func.sum(models.Transaction.amount_cents), 0)).where(
            models.Transaction.type == models.TX_DEPOSIT,
            models.Transaction.created_at >= start,
            models.Transaction.created_at <= end,
        )
    ) or 0
    purchases = db.scalar(
        select(func.coalesce(func.sum(models.Sale.total_cents), 0)).where(
            *_effective_sales_filter(),
            models.Sale.created_at >= start,
            models.Sale.created_at <= end,
        )
    ) or 0
    sales_count = db.scalar(
        select(func.count()).select_from(models.Sale).where(
            *_effective_sales_filter(),
            models.Sale.created_at >= start,
            models.Sale.created_at <= end,
        )
    ) or 0
    reversals_count = db.scalar(
        select(func.count()).select_from(models.Sale).where(
            models.Sale.reversal_of_sale_id.is_not(None),
            models.Sale.created_at >= start,
            models.Sale.created_at <= end,
        )
    ) or 0

    return {
        "date": day.isoformat(),
        "deposits_cents": int(deposits),
        "purchases_cents": int(purchases),
        "sales_count": int(sales_count),
        "reversals_count": int(reversals_count),
    }


def closing(db: Session) -> schemas.ClosingReportOut:
    """Relatorio de encerramento do acampamento.

    - Acampantes com saldo restante + destino (devolver / oferta / indefinido).
    - Equipe com saldo devedor (quanto cada um paga a igreja).
    """
    campers = list(
        db.scalars(
            select(models.Person)
            .where(models.Person.type == models.PERSON_CAMPER, models.Person.active.is_(True))
            .order_by(models.Person.name)
        )
    )
    closing_campers: list[schemas.ClosingCamper] = []
    total_refund = total_offering = total_undecided = 0
    for c in campers:
        if c.balance_cents <= 0:
            continue  # nada a tratar
        if c.final_disposition == models.DISPOSITION_REFUND:
            total_refund += c.balance_cents
        elif c.final_disposition == models.DISPOSITION_OFFERING:
            total_offering += c.balance_cents
        else:
            total_undecided += c.balance_cents
        closing_campers.append(
            schemas.ClosingCamper(
                id=c.id,
                name=c.name,
                room=c.room,
                balance_cents=c.balance_cents,
                final_disposition=c.final_disposition,
            )
        )

    staff = list(
        db.scalars(
            select(models.Person)
            .where(
                models.Person.type == models.PERSON_STAFF,
                models.Person.active.is_(True),
                models.Person.balance_cents < 0,
            )
            .order_by(models.Person.name)
        )
    )
    closing_staff = [
        schemas.ClosingStaff(id=s.id, name=s.name, debt_cents=-s.balance_cents)
        for s in staff
    ]
    total_staff_debt = sum(s.debt_cents for s in closing_staff)

    return schemas.ClosingReportOut(
        campers=closing_campers,
        total_to_refund_cents=total_refund,
        total_offering_cents=total_offering,
        total_undecided_cents=total_undecided,
        staff=closing_staff,
        total_staff_debt_cents=total_staff_debt,
    )
