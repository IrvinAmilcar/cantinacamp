"""Testes das regras de saldo por tipo de pessoa."""


def test_camper_initial_balance_and_history(client, make_camper):
    camper = make_camper(name="Joao", balance_cents=1500)
    assert camper["balance_cents"] == 1500

    txs = client.get(f"/people/{camper['id']}/transactions").json()
    assert len(txs) == 1
    assert txs[0]["type"] == "deposit"
    assert txs[0]["amount_cents"] == 1500


def test_initial_balance_requires_operator(client, operator):
    # sem operator_id e com saldo inicial -> 422 (validacao)
    r = client.post(
        "/people",
        json={"type": "camper", "name": "X", "responsible": "Mae",
              "initial_balance_cents": 1000},
    )
    assert r.status_code == 422
    # com operator_id -> ok
    r2 = client.post(
        "/people",
        json={"type": "camper", "name": "X", "responsible": "Mae",
              "initial_balance_cents": 1000, "operator_id": operator},
    )
    assert r2.status_code == 201


def test_camper_requires_responsible(client):
    # acampante sem responsavel -> 422
    r = client.post("/people", json={"type": "camper", "name": "Sem Resp"})
    assert r.status_code == 422
    # com responsavel -> ok
    r2 = client.post(
        "/people", json={"type": "camper", "name": "Com Resp", "responsible": "Pai e Mae"}
    )
    assert r2.status_code == 201


def test_staff_does_not_require_responsible(client):
    r = client.post("/people", json={"type": "staff", "name": "Tio"})
    assert r.status_code == 201


def test_staff_starts_at_zero_even_with_initial_balance(client):
    # staff ignora saldo inicial (e nao exige operador, pois nao move dinheiro)
    r = client.post(
        "/people",
        json={"type": "staff", "name": "Tio", "initial_balance_cents": 9999},
    )
    assert r.status_code == 201
    assert r.json()["balance_cents"] == 0


def test_manual_credit_increases_camper(client, make_camper, add_credit):
    camper = make_camper(balance_cents=1000)
    r = add_credit(camper["id"], 2500)
    assert r.status_code == 201
    assert client.get(f"/people/{camper['id']}").json()["balance_cents"] == 3500


def test_credit_must_be_positive(client, make_camper, add_credit):
    camper = make_camper()
    r = add_credit(camper["id"], 0)
    assert r.status_code == 422  # validacao pydantic (gt=0)


def test_credit_requires_valid_operator(client, make_camper):
    camper = make_camper()
    r = client.post(
        f"/people/{camper['id']}/credit",
        json={"amount_cents": 500, "operator_id": 99999},
    )
    assert r.status_code == 404  # operador inexistente


def test_camper_cannot_go_negative_on_purchase(client, make_camper, make_snack, post_sale):
    camper = make_camper(balance_cents=100)  # R$1,00
    snack = make_snack(price_cents=500)  # R$5,00
    r = post_sale(
        items=[{"snack_id": snack["id"], "qty": 1}],
        allocations=[{"person_id": camper["id"], "amount_cents": 500}],
    )
    assert r.status_code == 409
    # saldo intacto, nenhuma venda registrada
    assert client.get(f"/people/{camper['id']}").json()["balance_cents"] == 100
    assert client.get("/sales").json() == []


def test_staff_can_go_negative(client, make_staff, make_snack, post_sale):
    staff = make_staff()
    snack = make_snack(price_cents=500)
    r = post_sale(
        items=[{"snack_id": snack["id"], "qty": 2}],
        allocations=[{"person_id": staff["id"], "amount_cents": 1000}],
    )
    assert r.status_code == 201
    assert client.get(f"/people/{staff['id']}").json()["balance_cents"] == -1000


def test_staff_settlement_payment(client, make_staff, make_snack, post_sale, add_credit):
    staff = make_staff()
    snack = make_snack(price_cents=500)
    post_sale(
        items=[{"snack_id": snack["id"], "qty": 1}],
        allocations=[{"person_id": staff["id"], "amount_cents": 500}],
    )
    # acerto: paga a divida
    add_credit(staff["id"], 500)
    assert client.get(f"/people/{staff['id']}").json()["balance_cents"] == 0
