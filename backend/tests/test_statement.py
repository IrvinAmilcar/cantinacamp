"""Testes do extrato individual (saldo inicial, atual, totais e historico)."""


def test_statement_camper(client, make_camper, make_snack, post_sale, add_credit):
    camper = make_camper(name="Joao", balance_cents=2000)  # saldo inicial 20,00
    snack = make_snack(price_cents=500)

    # gasta 5,00
    post_sale(
        items=[{"snack_id": snack["id"], "qty": 1}],
        allocations=[{"person_id": camper["id"], "amount_cents": 500}],
    )
    # recarrega mais 10,00
    add_credit(camper["id"], 1000)

    st = client.get(f"/people/{camper['id']}/statement").json()
    assert st["initial_balance_cents"] == 2000
    assert st["current_balance_cents"] == 2500  # 2000 - 500 + 1000
    assert st["total_deposits_cents"] == 3000   # 2000 inicial + 1000 recarga
    assert st["total_spent_cents"] == 500
    assert st["person"]["name"] == "Joao"
    assert st["person"]["responsible"] == "Pai/Mae"
    # historico mais recente primeiro: a recarga de 1000 vem antes da compra
    assert st["transactions"][0]["amount_cents"] == 1000
    assert len(st["transactions"]) == 3  # deposito inicial + compra + recarga


def test_statement_staff_initial_is_zero(client, make_staff, make_snack, post_sale):
    staff = make_staff()
    snack = make_snack(price_cents=500)
    post_sale(
        items=[{"snack_id": snack["id"], "qty": 2}],
        allocations=[{"person_id": staff["id"], "amount_cents": 1000}],
    )
    st = client.get(f"/people/{staff['id']}/statement").json()
    assert st["initial_balance_cents"] == 0
    assert st["current_balance_cents"] == -1000
    assert st["total_spent_cents"] == 1000


def test_statement_not_found(client):
    assert client.get("/people/9999/statement").status_code == 404
