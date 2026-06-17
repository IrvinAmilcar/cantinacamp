"""Modelos do banco (SQLAlchemy 2.0).

REGRAS DE OURO desta modelagem:

1. DINHEIRO E SEMPRE INTEIRO EM CENTAVOS. Nunca float. R$ 5,00 == 500.
2. O HISTORICO (`Transaction`) E IMUTAVEL: nunca se faz UPDATE/DELETE numa
   transacao. Estorno = nova transacao reversa.
3. O SALDO (`Person.balance_cents`) E UM CACHE. A verdade e a soma das
   transacoes da pessoa. O cache so e alterado dentro da MESMA transacao SQL
   que insere a movimentacao (ver services/).
4. Acampante (`camper`) NUNCA fica negativo (CHECK no banco). Equipe (`staff`)
   pode ficar negativo (compra fiado, acerta no fim).
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


# Tipos de pessoa
PERSON_CAMPER = "camper"
PERSON_STAFF = "staff"

# Tipos de transacao (no ledger)
TX_DEPOSIT = "deposit"   # entrada de credito (+). Saldo inicial, recarga, acerto da equipe.
TX_PURCHASE = "purchase"  # compra (-).
TX_REVERSAL = "reversal"  # estorno de uma transacao anterior (sinal oposto).

# Destino do saldo do acampante no fim do acampamento
DISPOSITION_REFUND = "refund"     # devolver aos pais
DISPOSITION_OFFERING = "offering"  # fica de oferta para a igreja


class Person(Base):
    __tablename__ = "people"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    type: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    # Para acampante: quarto/equipe. Para staff: funcao/area (opcional).
    room: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    # Para acampante: responsavel/lider (pais). Para staff: normalmente vazio.
    responsible: Mapped[str | None] = mapped_column(String(120), nullable=True)

    # CACHE do saldo. Verdade = soma das transacoes.
    balance_cents: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # Saldo com que a pessoa entrou no cadastro (acampante: pre-pago; staff: 0).
    # Guardado como snapshot para o extrato exibir "saldo inicial".
    initial_balance_cents: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Destino do saldo no encerramento (so faz sentido para acampante).
    final_disposition: Mapped[str | None] = mapped_column(String(10), nullable=True)

    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_now)

    transactions: Mapped[list["Transaction"]] = relationship(back_populates="person")

    __table_args__ = (
        CheckConstraint(
            "type IN ('camper','staff')", name="ck_person_type"
        ),
        # Rede de seguranca: acampante nunca negativo; staff pode.
        CheckConstraint(
            "type = 'staff' OR balance_cents >= 0", name="ck_camper_non_negative"
        ),
        CheckConstraint(
            "final_disposition IS NULL OR final_disposition IN ('refund','offering')",
            name="ck_disposition",
        ),
        # Acampante precisa ter responsavel (pai/mae). Staff e isento.
        CheckConstraint(
            "type = 'staff' OR (responsible IS NOT NULL AND trim(responsible) <> '')",
            name="ck_camper_responsible",
        ),
    )


class Snack(Base):
    __tablename__ = "snacks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    price_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_now)

    __table_args__ = (
        CheckConstraint("price_cents >= 0", name="ck_snack_price_non_negative"),
    )


class Operator(Base):
    """Atendente que opera o caixa. Sem senha no v1 (so identificacao)."""

    __tablename__ = "operators"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_now)


class Sale(Base):
    """Evento de venda. Pode ter 1 (individual) ou N participantes (conjunta).

    Os ITENS pertencem a venda; as PARCELAS por pessoa ficam no ledger
    (`Transaction`) ligadas a esta venda via sale_id.
    """

    __tablename__ = "sales"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_now, index=True)
    operator_id: Mapped[int | None] = mapped_column(ForeignKey("operators.id"), nullable=True)
    total_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    participant_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Estorno: se esta venda foi estornada, aponta para a venda-estorno.
    reversed_by_sale_id: Mapped[int | None] = mapped_column(ForeignKey("sales.id"), nullable=True)
    # Se ESTA venda e um estorno, aponta para a venda original.
    reversal_of_sale_id: Mapped[int | None] = mapped_column(ForeignKey("sales.id"), nullable=True)

    items: Mapped[list["SaleItem"]] = relationship(
        back_populates="sale", cascade="all, delete-orphan"
    )
    transactions: Mapped[list["Transaction"]] = relationship(back_populates="sale")

    __table_args__ = (
        CheckConstraint("total_cents >= 0", name="ck_sale_total_non_negative"),
        CheckConstraint("participant_count >= 1", name="ck_sale_participants"),
    )


class SaleItem(Base):
    """Item de uma venda, com PRECO CONGELADO no momento da venda.

    Guardamos name_snapshot e unit_price_cents porque o cardapio muda, mas o
    historico precisa refletir o que foi cobrado naquele momento.
    """

    __tablename__ = "sale_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sale_id: Mapped[int] = mapped_column(ForeignKey("sales.id"), nullable=False, index=True)
    snack_id: Mapped[int | None] = mapped_column(ForeignKey("snacks.id"), nullable=True)
    name_snapshot: Mapped[str] = mapped_column(String(120), nullable=False)
    unit_price_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    qty: Mapped[int] = mapped_column(Integer, nullable=False)
    line_total_cents: Mapped[int] = mapped_column(Integer, nullable=False)

    sale: Mapped["Sale"] = relationship(back_populates="items")

    __table_args__ = (
        CheckConstraint("qty >= 1", name="ck_item_qty"),
    )


class Transaction(Base):
    """LEDGER imutavel. Fonte da verdade do saldo.

    amount_cents e SINALIZADO:
      * deposit  -> positivo (+)
      * purchase -> negativo (-)
      * reversal -> sinal oposto ao da transacao original

    balance_cents da pessoa == SUM(amount_cents) das transacoes dela.
    """

    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("people.id"), nullable=False, index=True)
    type: Mapped[str] = mapped_column(String(10), nullable=False)
    amount_cents: Mapped[int] = mapped_column(Integer, nullable=False)  # sinalizado
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_now, index=True)
    operator_id: Mapped[int | None] = mapped_column(ForeignKey("operators.id"), nullable=True)
    sale_id: Mapped[int | None] = mapped_column(ForeignKey("sales.id"), nullable=True, index=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Para estorno: aponta para a transacao original revertida.
    reverses_transaction_id: Mapped[int | None] = mapped_column(
        ForeignKey("transactions.id"), nullable=True
    )

    person: Mapped["Person"] = relationship(back_populates="transactions")
    sale: Mapped["Sale"] = relationship(back_populates="transactions")

    __table_args__ = (
        CheckConstraint("type IN ('deposit','purchase','reversal')", name="ck_tx_type"),
    )
