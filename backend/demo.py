"""Demonstracao do CantinaCamp ponta a ponta, com valores em REAIS.

Roda um cenario realista (cadastro, compra individual, compra conjunta, equipe
no negativo, extrato, dashboard e encerramento) num banco TEMPORARIO isolado,
sem tocar nos dados reais. Mostra como os centavos viram "R$ X,XX" na exibicao.

Uso:
    .venv/Scripts/python demo.py
"""
from __future__ import annotations

import os
import tempfile

# Banco temporario isolado (nao mexe nos dados reais) ANTES de importar o app.
os.environ["CANTINA_DATA_DIR"] = tempfile.mkdtemp(prefix="cantina_demo_")
os.environ["CANTINA_BACKUP_INTERVAL"] = "0"
os.environ["CANTINA_SEED"] = "0"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


def brl(cents: int) -> str:
    """Converte centavos (inteiro) para 'R$ 25,00' no formato brasileiro."""
    sinal = "-" if cents < 0 else ""
    inteiro, centavos = divmod(abs(cents), 100)
    inteiro_fmt = f"{inteiro:,}".replace(",", ".")  # separador de milhar
    return f"{sinal}R$ {inteiro_fmt},{centavos:02d}"


def titulo(t: str) -> None:
    print(f"\n{'=' * 60}\n  {t}\n{'=' * 60}")


with TestClient(app) as c:
    def bal(pid: int) -> str:
        return brl(c.get(f"/people/{pid}").json()["balance_cents"])

    titulo("1. PRIMEIRA INICIALIZACAO")
    setup = c.get("/setup").json()
    print(f"Precisa configurar? {setup['needs_setup']}  (nenhum operador ainda)")

    # 1o adm informa o nome
    op = c.post("/operators", json={"name": "Tio Responsavel"}).json()
    print(f"Operador cadastrado: {op['name']} (id {op['id']})")
    OP = op["id"]

    titulo("2. CARDAPIO")
    coxinha = c.post("/snacks", json={"name": "Coxinha", "price_cents": 500}).json()
    refri = c.post("/snacks", json={"name": "Refrigerante", "price_cents": 450}).json()
    for s in c.get("/snacks").json():
        print(f"  - {s['name']:<14} {brl(s['price_cents'])}")

    titulo("3. CADASTRO DE PESSOAS")
    joao = c.post("/people", json={
        "type": "camper", "name": "Joao Silva", "room": "Quarto 1 - Leoes",
        "responsible": "Carlos e Ana Silva", "initial_balance_cents": 1500,
        "operator_id": OP}).json()
    maria = c.post("/people", json={
        "type": "camper", "name": "Maria Souza", "room": "Quarto 2 - Aguias",
        "responsible": "Ana Souza", "initial_balance_cents": 5000,
        "operator_id": OP}).json()
    pedro = c.post("/people", json={
        "type": "camper", "name": "Pedro Santos", "room": "Quarto 1 - Leoes",
        "responsible": "Roberto Santos", "initial_balance_cents": 100,
        "operator_id": OP}).json()
    marcos = c.post("/people", json={"type": "staff", "name": "Tio Marcos (Cozinha)"}).json()
    for p in [joao, maria, pedro, marcos]:
        tipo = "ACAMPANTE" if p["type"] == "camper" else "EQUIPE   "
        print(f"  [{tipo}] {p['name']:<22} saldo inicial: {brl(p['initial_balance_cents'])}")

    titulo("4. COMPRA INDIVIDUAL: Joao compra 1 coxinha")
    c.post("/sales", json={
        "items": [{"snack_id": coxinha["id"], "qty": 1}],
        "allocations": [{"person_id": joao["id"], "amount_cents": 500}],
        "operator_id": OP})
    print(f"  Saldo do Joao agora: {bal(joao['id'])}")

    titulo("5. COMPRA CONJUNTA: Pedro (so R$1) + Maria dividem 2 coxinhas (R$10)")
    print("  Pedro paga R$ 1,00 e Maria cobre os R$ 9,00 restantes")
    r = c.post("/sales", json={
        "items": [{"snack_id": coxinha["id"], "qty": 2}],
        "allocations": [
            {"person_id": pedro["id"], "amount_cents": 100},
            {"person_id": maria["id"], "amount_cents": 900},
        ],
        "operator_id": OP})
    print(f"  Status: {r.status_code} (criada)")
    print(f"  Pedro: {bal(pedro['id'])}   Maria: {bal(maria['id'])}")

    titulo("6. ACAMPANTE SEM SALDO: Pedro (R$0) tenta comprar sozinho")
    r = c.post("/sales", json={
        "items": [{"snack_id": coxinha["id"], "qty": 1}],
        "allocations": [{"person_id": pedro["id"], "amount_cents": 500}],
        "operator_id": OP})
    print(f"  Status: {r.status_code} -> {r.json()['detail']}")

    titulo("7. EQUIPE COMPRA FIADO (pode ficar negativo)")
    c.post("/sales", json={
        "items": [{"snack_id": refri["id"], "qty": 3}],
        "allocations": [{"person_id": marcos["id"], "amount_cents": 1350}],
        "operator_id": OP})
    print(f"  Saldo do Tio Marcos: {bal(marcos['id'])} (deve pagar no fim)")

    titulo("8. EXTRATO DO JOAO (tela 'clica no acampante')")
    st = c.get(f"/people/{joao['id']}/statement").json()
    print(f"  Saldo inicial: {brl(st['initial_balance_cents'])}")
    print(f"  Saldo atual:   {brl(st['current_balance_cents'])}")
    print(f"  Total gasto:   {brl(st['total_spent_cents'])}")
    print("  Historico:")
    for t in st["transactions"]:
        print(f"    {t['created_at'][:19]}  {t['type']:<9} {brl(t['amount_cents'])}")

    titulo("9. DASHBOARD")
    d = c.get("/reports/dashboard").json()
    print(f"  Total creditos (entrou):  {brl(d['total_deposits_cents'])}")
    print(f"  Total consumido:          {brl(d['total_purchases_cents'])}")
    print(f"  Saldo retido (acampantes):{brl(d['campers_retained_cents'])}")
    print(f"  Divida da equipe:         {brl(d['staff_debt_cents'])}")
    print("  Mais vendidos:", ", ".join(f"{s['name']} ({s['qty']})" for s in d["top_snacks"]))

    titulo("10. ENCERRAMENTO")
    # define destinos do saldo restante
    c.patch(f"/people/{maria['id']}/disposition", json={"final_disposition": "refund"})
    c.patch(f"/people/{joao['id']}/disposition", json={"final_disposition": "offering"})
    rep = c.get("/reports/closing").json()
    print(f"  A devolver aos pais: {brl(rep['total_to_refund_cents'])}")
    print(f"  Vira oferta:         {brl(rep['total_offering_cents'])}")
    print(f"  Ainda indefinido:    {brl(rep['total_undecided_cents'])}")
    print(f"  Equipe deve pagar:   {brl(rep['total_staff_debt_cents'])}")
    for s in rep["staff"]:
        print(f"    - {s['name']}: {brl(s['debt_cents'])}")

    titulo("11. AUDITORIA (saldo x historico bate?)")
    a = c.get("/admin/audit").json()
    print(f"  Conferido: {a['checked']} pessoas | Tudo certo: {a['ok']}")

print("\nFim da demonstracao.\n")
