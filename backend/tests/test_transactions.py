"""Testes de estorno de deposito (recarga lancada por engano)."""


def _last_deposit_id(client, person_id):
    txs = client.get(f"/people/{person_id}/transactions").json()
    deposits = [t for t in txs if t["type"] == "deposit"]
    return deposits[0]["id"]


def test_reverse_deposit_ok(client, make_camper, operator):
    camper = make_camper(balance_cents=1000)  # recarga inicial
    dep_id = _last_deposit_id(client, camper["id"])
    r = client.post(f"/transactions/{dep_id}/reverse", json={"operator_id": operator})
    assert r.status_code == 201
    assert client.get(f"/people/{camper['id']}").json()["balance_cents"] == 0


def test_reverse_deposit_blocked_if_camper_would_go_negative(
    client, make_camper, make_snack, post_sale, operator
):
    camper = make_camper(balance_cents=1000)
    dep_id = _last_deposit_id(client, camper["id"])
    snack = make_snack(price_cents=500)
    # gasta metade
    post_sale(
        items=[{"snack_id": snack["id"], "qty": 1}],
        allocations=[{"person_id": camper["id"], "amount_cents": 500}],
    )
    # estornar a recarga de 1000 deixaria saldo em -500 -> bloqueado
    r = client.post(f"/transactions/{dep_id}/reverse", json={"operator_id": operator})
    assert r.status_code == 409
    assert client.get(f"/people/{camper['id']}").json()["balance_cents"] == 500


def test_cannot_reverse_deposit_twice(client, make_camper, operator):
    camper = make_camper(balance_cents=1000)
    dep_id = _last_deposit_id(client, camper["id"])
    client.post(f"/transactions/{dep_id}/reverse", json={"operator_id": operator})
    r = client.post(f"/transactions/{dep_id}/reverse", json={"operator_id": operator})
    assert r.status_code == 400
