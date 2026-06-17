"""Schemas Pydantic v2 (contratos da API).

Convencao monetaria: a API SEMPRE troca dinheiro em CENTAVOS (int). O frontend
e responsavel por converter reais <-> centavos. Assim nunca passamos float em
dinheiro pela rede.
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

PersonType = Literal["camper", "staff"]
Disposition = Literal["refund", "offering"]


# ---------------------------------------------------------------- Operators
class OperatorCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class OperatorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    active: bool


# ---------------------------------------------------------------- Snacks
class SnackCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    price_cents: int = Field(ge=0)


class SnackUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    price_cents: int | None = Field(default=None, ge=0)
    active: bool | None = None


class SnackOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    price_cents: int
    active: bool


# ---------------------------------------------------------------- People
class PersonCreate(BaseModel):
    type: PersonType
    name: str = Field(min_length=1, max_length=120)
    room: str | None = Field(default=None, max_length=120)
    responsible: str | None = Field(default=None, max_length=120)
    # Saldo inicial em centavos. So aceito para acampante (>= 0).
    # Para staff e ignorado (sempre comeca em 0).
    initial_balance_cents: int = Field(default=0, ge=0)
    # Obrigatorio quando ha saldo inicial (gera um deposito que precisa de dono).
    operator_id: int | None = None

    @model_validator(mode="after")
    def _require_operator_for_initial_balance(self):
        if (
            self.type == "camper"
            and self.initial_balance_cents > 0
            and self.operator_id is None
        ):
            raise ValueError(
                "operator_id e obrigatorio quando ha saldo inicial (lancamento de dinheiro)."
            )
        return self

    @model_validator(mode="after")
    def _camper_requires_responsible(self):
        if self.type == "camper" and not (self.responsible and self.responsible.strip()):
            raise ValueError("Acampante exige um responsavel (nome do pai/mae).")
        return self


class PersonUpdate(BaseModel):
    """Edicao de cadastro. NUNCA inclui saldo: saldo so muda via transacao."""

    name: str | None = Field(default=None, min_length=1, max_length=120)
    room: str | None = Field(default=None, max_length=120)
    responsible: str | None = Field(default=None, max_length=120)
    active: bool | None = None


class DispositionUpdate(BaseModel):
    final_disposition: Disposition | None


class PersonOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    type: PersonType
    name: str
    room: str | None
    responsible: str | None
    balance_cents: int
    initial_balance_cents: int
    final_disposition: Disposition | None
    active: bool
    created_at: datetime


# ---------------------------------------------------------------- Credit (deposito)
class CreditCreate(BaseModel):
    """Adiciona credito (deposito). Para acampante: recarga (so aumenta).
    Para staff: acerto/pagamento que reduz a divida."""

    amount_cents: int = Field(gt=0)
    operator_id: int  # obrigatorio: toda movimentacao tem dono
    note: str | None = None


# ---------------------------------------------------------------- Sales
class SaleItemIn(BaseModel):
    snack_id: int
    qty: int = Field(ge=1)


class SaleAllocationIn(BaseModel):
    person_id: int
    amount_cents: int = Field(ge=0)


class SaleCreate(BaseModel):
    """Cria uma venda (individual ou conjunta).

    - items: o que foi comprado (precos vem do cardapio atual, congelados).
    - allocations: quanto debitar de cada participante. A SOMA das parcelas
      deve bater com o total dos itens.
    """

    items: list[SaleItemIn] = Field(min_length=1)
    allocations: list[SaleAllocationIn] = Field(min_length=1)
    operator_id: int  # obrigatorio: toda venda tem dono
    note: str | None = None

    @field_validator("allocations")
    @classmethod
    def _unique_people(cls, v: list[SaleAllocationIn]) -> list[SaleAllocationIn]:
        ids = [a.person_id for a in v]
        if len(ids) != len(set(ids)):
            raise ValueError("Cada participante so pode aparecer uma vez na venda.")
        return v


class SaleItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    snack_id: int | None
    name_snapshot: str
    unit_price_cents: int
    qty: int
    line_total_cents: int


class SaleAllocationOut(BaseModel):
    person_id: int
    person_name: str
    amount_cents: int


class SaleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    operator_id: int | None
    total_cents: int
    participant_count: int
    note: str | None
    reversed_by_sale_id: int | None
    reversal_of_sale_id: int | None
    items: list[SaleItemOut]


class ReverseRequest(BaseModel):
    operator_id: int  # obrigatorio: todo estorno tem dono
    note: str | None = None


# ---------------------------------------------------------------- Transactions
class TransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    person_id: int
    type: str
    amount_cents: int
    created_at: datetime
    operator_id: int | None
    sale_id: int | None
    note: str | None
    reverses_transaction_id: int | None


class PersonStatement(BaseModel):
    """Extrato individual: tela 'clica no acampante/equipe -> ve tudo'."""

    person: PersonOut
    initial_balance_cents: int
    current_balance_cents: int
    total_deposits_cents: int   # somatorio das recargas/creditos (type=deposit)
    total_spent_cents: int      # somatorio das compras (type=purchase, em valor absoluto)
    transactions: list[TransactionOut]  # mais recentes primeiro


# ---------------------------------------------------------------- Reports
class TopSnack(BaseModel):
    snack_id: int | None
    name: str
    qty: int


class DashboardOut(BaseModel):
    total_deposits_cents: int          # total de creditos que entraram (acampantes)
    total_purchases_cents: int         # total consumido em compras
    campers_retained_cents: int        # saldo ainda nos cartoes dos acampantes
    staff_debt_cents: int              # quanto a equipe deve (valor positivo)
    camper_count: int
    staff_count: int
    sales_count: int
    top_snacks: list[TopSnack]


class ClosingCamper(BaseModel):
    id: int
    name: str
    room: str | None
    balance_cents: int
    final_disposition: Disposition | None


class ClosingStaff(BaseModel):
    id: int
    name: str
    debt_cents: int  # positivo = quanto deve pagar


class ClosingReportOut(BaseModel):
    campers: list[ClosingCamper]
    total_to_refund_cents: int
    total_offering_cents: int
    total_undecided_cents: int
    staff: list[ClosingStaff]
    total_staff_debt_cents: int


class AuditMismatch(BaseModel):
    person_id: int
    name: str
    cached_balance_cents: int
    computed_balance_cents: int


class AuditOut(BaseModel):
    ok: bool
    checked: int
    mismatches: list[AuditMismatch]


# ---------------------------------------------------------------- Setup / bootstrap
class SetupStatus(BaseModel):
    """Estado de inicializacao, para o frontend decidir qual tela mostrar.

    needs_setup == True  -> primeira inicializacao (tela "Informe seu nome").
    needs_setup == False -> ja ha operadores (tela "Quem esta operando?").
    Os contadores ajudam a pagina inicial a sugerir proximos passos.
    """

    needs_setup: bool
    operators: int
    campers: int
    staff: int
    snacks: int
