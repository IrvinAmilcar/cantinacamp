"""Regras de negocio e operacoes atomicas.

Todas as funcoes que mexem em saldo seguem o mesmo padrao seguro:

  1. A sessao ja esta numa transacao BEGIN IMMEDIATE (lock de escrita),
     entao ninguem mais consegue escrever ao mesmo tempo (2 quiosques OK).
  2. Lemos o saldo atual, validamos as regras do TIPO da pessoa.
  3. Inserimos a(s) transacao(oes) no ledger (historico imutavel) E
     atualizamos o cache `balance_cents` na MESMA transacao.
  4. commit() -> tudo ou nada.

Invariantes garantidas:
  * Acampante nunca fica negativo (validado aqui + CHECK no banco).
  * Equipe pode ficar negativo (compra fiado).
  * Saldo sempre == soma das transacoes da pessoa.
"""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import models, schemas


class BusinessError(Exception):
    """Erro de regra de negocio -> vira HTTP 400/409 no router."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


# ----------------------------------------------------------------- helpers
def _get_person(db: Session, person_id: int, *, active_only: bool = True) -> models.Person:
    person = db.get(models.Person, person_id)
    if person is None or (active_only and not person.active):
        raise BusinessError(f"Pessoa {person_id} nao encontrada.", status_code=404)
    return person


def _get_operator(db: Session, operator_id: int) -> models.Operator:
    op = db.get(models.Operator, operator_id)
    if op is None or not op.active:
        raise BusinessError(
            f"Operador {operator_id} nao encontrado ou inativo.", status_code=404
        )
    return op


def _apply_delta(person: models.Person, delta_cents: int) -> None:
    """Aplica a variacao no cache de saldo, validando o piso por tipo."""
    new_balance = person.balance_cents + delta_cents
    if person.type == models.PERSON_CAMPER and new_balance < 0:
        raise BusinessError(
            f"Saldo insuficiente para {person.name}: "
            f"saldo R$ {person.balance_cents / 100:.2f}, "
            f"faltam R$ {(-new_balance) / 100:.2f}.",
            status_code=409,
        )
    person.balance_cents = new_balance


# ----------------------------------------------------------------- people
def create_person(db: Session, data: schemas.PersonCreate) -> models.Person:
    # Saldo inicial so vale para acampante; staff sempre entra em 0.
    initial = data.initial_balance_cents if data.type == models.PERSON_CAMPER else 0
    person = models.Person(
        type=data.type,
        name=data.name.strip(),
        room=(data.room or None),
        responsible=(data.responsible.strip() if data.responsible else None),
        balance_cents=0,
        initial_balance_cents=initial,
    )
    db.add(person)
    db.flush()  # garante person.id

    # Acampante pode ter saldo inicial (pre-pago). Staff sempre comeca em 0.
    if data.type == models.PERSON_CAMPER and data.initial_balance_cents > 0:
        _get_operator(db, data.operator_id)  # type: ignore[arg-type]  # schema garante != None
        _deposit(
            db,
            person,
            data.initial_balance_cents,
            operator_id=data.operator_id,
            note="Saldo inicial (cadastro)",
        )

    db.commit()
    db.refresh(person)
    return person


def update_person(db: Session, person_id: int, data: schemas.PersonUpdate) -> models.Person:
    person = _get_person(db, person_id, active_only=False)
    if data.name is not None:
        person.name = data.name.strip()
    if data.room is not None:
        person.room = data.room or None
    if data.responsible is not None:
        new_resp = data.responsible.strip()
        if person.type == models.PERSON_CAMPER and not new_resp:
            raise BusinessError("Acampante exige um responsavel (nome do pai/mae).")
        person.responsible = new_resp or None
    if data.active is not None:
        person.active = data.active
    db.commit()
    db.refresh(person)
    return person


def set_disposition(
    db: Session, person_id: int, disposition: str | None
) -> models.Person:
    person = _get_person(db, person_id, active_only=False)
    if person.type != models.PERSON_CAMPER:
        raise BusinessError("Destino de saldo so se aplica a acampantes.")
    person.final_disposition = disposition
    db.commit()
    db.refresh(person)
    return person


# ----------------------------------------------------------------- deposits
def _deposit(
    db: Session,
    person: models.Person,
    amount_cents: int,
    *,
    operator_id: int | None,
    note: str | None,
) -> models.Transaction:
    """Insere deposito (+) e atualiza o cache. NAO faz commit (caller decide)."""
    if amount_cents <= 0:
        raise BusinessError("Valor do credito deve ser positivo.")
    tx = models.Transaction(
        person_id=person.id,
        type=models.TX_DEPOSIT,
        amount_cents=amount_cents,
        operator_id=operator_id,
        note=note,
    )
    db.add(tx)
    _apply_delta(person, amount_cents)
    db.flush()
    return tx


def add_credit(
    db: Session, person_id: int, data: schemas.CreditCreate
) -> models.Transaction:
    """Adiciona credito.

    Acampante: recarga (saldo so sobe, regra de "nunca diminuir manualmente").
    Equipe: pagamento/acerto que reduz a divida (saldo negativo sobe rumo a 0).
    """
    person = _get_person(db, person_id)
    _get_operator(db, data.operator_id)
    tx = _deposit(
        db,
        person,
        data.amount_cents,
        operator_id=data.operator_id,
        note=data.note or "Recarga de credito",
    )
    db.commit()
    db.refresh(tx)
    return tx


# ----------------------------------------------------------------- sales
def create_sale(db: Session, data: schemas.SaleCreate) -> models.Sale:
    """Cria uma venda individual ou conjunta, de forma atomica.

    Valida: itens existem, soma das parcelas == total dos itens, e o piso de
    saldo de cada participante (acampante nao pode ficar negativo).
    """
    # 0) Operador obrigatorio (rastreabilidade).
    _get_operator(db, data.operator_id)

    # 1) Resolve itens com preco congelado do cardapio atual.
    snack_ids = [it.snack_id for it in data.items]
    snacks = {
        s.id: s
        for s in db.scalars(select(models.Snack).where(models.Snack.id.in_(snack_ids)))
    }
    items: list[models.SaleItem] = []
    total = 0
    for it in data.items:
        snack = snacks.get(it.snack_id)
        if snack is None:
            raise BusinessError(f"Lanche {it.snack_id} nao encontrado.", status_code=404)
        line_total = snack.price_cents * it.qty
        total += line_total
        items.append(
            models.SaleItem(
                snack_id=snack.id,
                name_snapshot=snack.name,
                unit_price_cents=snack.price_cents,
                qty=it.qty,
                line_total_cents=line_total,
            )
        )

    # 2) A soma das parcelas TEM que bater com o total dos itens.
    alloc_total = sum(a.amount_cents for a in data.allocations)
    if alloc_total != total:
        raise BusinessError(
            "A soma das parcelas dos participantes "
            f"(R$ {alloc_total / 100:.2f}) nao confere com o total da compra "
            f"(R$ {total / 100:.2f})."
        )

    # 3) Carrega participantes e valida saldo ANTES de gravar qualquer coisa.
    people: dict[int, models.Person] = {}
    for alloc in data.allocations:
        person = _get_person(db, alloc.person_id)
        people[alloc.person_id] = person
        # checagem do piso (sem aplicar ainda) para falhar cedo
        projected = person.balance_cents - alloc.amount_cents
        if person.type == models.PERSON_CAMPER and projected < 0:
            raise BusinessError(
                f"Saldo insuficiente para {person.name}: "
                f"saldo R$ {person.balance_cents / 100:.2f}, "
                f"parcela R$ {alloc.amount_cents / 100:.2f}.",
                status_code=409,
            )

    # 4) Tudo validado: grava a venda, itens e o ledger.
    sale = models.Sale(
        operator_id=data.operator_id,
        total_cents=total,
        participant_count=len(data.allocations),
        note=data.note,
        items=items,
    )
    db.add(sale)
    db.flush()  # garante sale.id

    for alloc in data.allocations:
        person = people[alloc.person_id]
        db.add(
            models.Transaction(
                person_id=person.id,
                type=models.TX_PURCHASE,
                amount_cents=-alloc.amount_cents,  # sinalizado (saida)
                operator_id=data.operator_id,
                sale_id=sale.id,
                note=data.note,
            )
        )
        _apply_delta(person, -alloc.amount_cents)

    db.commit()
    db.refresh(sale)
    return sale


def reverse_sale(
    db: Session, sale_id: int, data: schemas.ReverseRequest
) -> models.Sale:
    """Estorna uma venda: cria uma venda-estorno e transacoes reversas (+).

    Nada e apagado. A venda original fica marcada como estornada.
    """
    _get_operator(db, data.operator_id)
    sale = db.get(models.Sale, sale_id)
    if sale is None:
        raise BusinessError("Venda nao encontrada.", status_code=404)
    if sale.reversal_of_sale_id is not None:
        raise BusinessError("Nao e possivel estornar um estorno.")
    if sale.reversed_by_sale_id is not None:
        raise BusinessError("Esta venda ja foi estornada.")

    original_txs = list(
        db.scalars(
            select(models.Transaction).where(
                models.Transaction.sale_id == sale.id,
                models.Transaction.type == models.TX_PURCHASE,
            )
        )
    )

    # Venda-estorno (sem itens; o registro de itens fica na venda original).
    reversal = models.Sale(
        operator_id=data.operator_id,
        total_cents=sale.total_cents,
        participant_count=sale.participant_count,
        note=data.note or f"Estorno da venda #{sale.id}",
        reversal_of_sale_id=sale.id,
    )
    db.add(reversal)
    db.flush()

    for otx in original_txs:
        person = _get_person(db, otx.person_id, active_only=False)
        # estorno de compra devolve dinheiro (+): nunca viola piso do acampante.
        db.add(
            models.Transaction(
                person_id=person.id,
                type=models.TX_REVERSAL,
                amount_cents=-otx.amount_cents,  # otx e negativo -> vira positivo
                operator_id=data.operator_id,
                sale_id=reversal.id,
                reverses_transaction_id=otx.id,
                note=data.note or f"Estorno da venda #{sale.id}",
            )
        )
        _apply_delta(person, -otx.amount_cents)

    sale.reversed_by_sale_id = reversal.id
    db.commit()
    db.refresh(reversal)
    return reversal


def reverse_deposit(
    db: Session, transaction_id: int, data: schemas.ReverseRequest
) -> models.Transaction:
    """Estorna um deposito (ex: recarga lancada por engano).

    Atencao: para acampante, se o dinheiro ja foi gasto, o estorno deixaria o
    saldo negativo -> e bloqueado (regra do piso).
    """
    _get_operator(db, data.operator_id)
    tx = db.get(models.Transaction, transaction_id)
    if tx is None:
        raise BusinessError("Transacao nao encontrada.", status_code=404)
    if tx.type != models.TX_DEPOSIT:
        raise BusinessError("So e possivel estornar depositos por aqui.")

    already = db.scalar(
        select(func.count())
        .select_from(models.Transaction)
        .where(models.Transaction.reverses_transaction_id == tx.id)
    )
    if already:
        raise BusinessError("Este deposito ja foi estornado.")

    person = _get_person(db, tx.person_id, active_only=False)
    reversal = models.Transaction(
        person_id=person.id,
        type=models.TX_REVERSAL,
        amount_cents=-tx.amount_cents,  # deposito e positivo -> vira negativo
        operator_id=data.operator_id,
        reverses_transaction_id=tx.id,
        note=data.note or "Estorno de deposito",
    )
    db.add(reversal)
    _apply_delta(person, -tx.amount_cents)  # valida piso do acampante
    db.commit()
    db.refresh(reversal)
    return reversal


# ----------------------------------------------------------------- statement
def person_statement(db: Session, person_id: int) -> schemas.PersonStatement:
    """Extrato individual: saldo inicial, saldo atual, totais e historico."""
    person = _get_person(db, person_id, active_only=False)
    txs = list(
        db.scalars(
            select(models.Transaction)
            .where(models.Transaction.person_id == person.id)
            .order_by(
                models.Transaction.created_at.desc(), models.Transaction.id.desc()
            )
        )
    )
    total_deposits = sum(t.amount_cents for t in txs if t.type == models.TX_DEPOSIT)
    total_spent = sum(-t.amount_cents for t in txs if t.type == models.TX_PURCHASE)
    return schemas.PersonStatement(
        person=schemas.PersonOut.model_validate(person),
        initial_balance_cents=person.initial_balance_cents,
        current_balance_cents=person.balance_cents,
        total_deposits_cents=total_deposits,
        total_spent_cents=total_spent,
        transactions=[schemas.TransactionOut.model_validate(t) for t in txs],
    )


# ----------------------------------------------------------------- audit
def audit_balances(db: Session) -> schemas.AuditOut:
    """Recalcula o saldo de cada pessoa a partir do ledger e compara com o cache."""
    computed = dict(
        db.execute(
            select(
                models.Transaction.person_id,
                func.coalesce(func.sum(models.Transaction.amount_cents), 0),
            ).group_by(models.Transaction.person_id)
        ).all()
    )
    mismatches: list[schemas.AuditMismatch] = []
    people = list(db.scalars(select(models.Person)))
    for p in people:
        comp = int(computed.get(p.id, 0))
        if comp != p.balance_cents:
            mismatches.append(
                schemas.AuditMismatch(
                    person_id=p.id,
                    name=p.name,
                    cached_balance_cents=p.balance_cents,
                    computed_balance_cents=comp,
                )
            )
    return schemas.AuditOut(ok=not mismatches, checked=len(people), mismatches=mismatches)


def recompute_balance(db: Session, person_id: int) -> models.Person:
    """Forca o cache a refletir a soma do ledger (correcao manual de auditoria)."""
    person = _get_person(db, person_id, active_only=False)
    comp = db.scalar(
        select(func.coalesce(func.sum(models.Transaction.amount_cents), 0)).where(
            models.Transaction.person_id == person.id
        )
    )
    person.balance_cents = int(comp or 0)
    db.commit()
    db.refresh(person)
    return person
