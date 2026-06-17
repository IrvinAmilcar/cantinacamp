"""Testes de vendas individuais, compra conjunta e estorno."""


def test_individual_sale_debits_balance(client, make_camper, make_snack, post_sale):
    camper = make_camper(balance_cents=2000)
    snack = make_snack(price_cents=500)
    r = post_sale(
        items=[{"snack_id": snack["id"], "qty": 2}],
        allocations=[{"person_id": camper["id"], "amount_cents": 1000}],
    )
    assert r.status_code == 201
    sale = r.json()
    assert sale["total_cents"] == 1000
    assert sale["participant_count"] == 1
    assert client.get(f"/people/{camper['id']}").json()["balance_cents"] == 1000


def test_joint_purchase_custom_split(client, make_camper, make_snack, post_sale):
    # Cenario do briefing: pobre tem 1, rico tem 10, 2 coxinhas de 5 = 10 total.
    poor = make_camper(name="Pobre", balance_cents=100)
    rich = make_camper(name="Rico", balance_cents=1000)
    snack = make_snack(price_cents=500)

    r = post_sale(
        items=[{"snack_id": snack["id"], "qty": 2}],  # total 1000
        allocations=[
            {"person_id": poor["id"], "amount_cents": 100},   # pobre paga 1
            {"person_id": rich["id"], "amount_cents": 900},   # rico paga 9
        ],
    )
    assert r.status_code == 201
    assert r.json()["participant_count"] == 2
    assert client.get(f"/people/{poor['id']}").json()["balance_cents"] == 0
    assert client.get(f"/people/{rich['id']}").json()["balance_cents"] == 100


def test_joint_allocation_sum_must_match_total(client, make_camper, make_snack, post_sale):
    a = make_camper(name="A", balance_cents=1000)
    b = make_camper(name="B", balance_cents=1000)
    snack = make_snack(price_cents=500)
    r = post_sale(
        items=[{"snack_id": snack["id"], "qty": 2}],  # total 1000
        allocations=[
            {"person_id": a["id"], "amount_cents": 100},
            {"person_id": b["id"], "amount_cents": 100},  # soma 200 != 1000
        ],
    )
    assert r.status_code == 400


def test_joint_purchase_atomic_all_or_nothing(client, make_camper, make_snack, post_sale):
    # Se um participante (acampante) ficaria negativo, a venda inteira falha.
    poor = make_camper(name="Pobre", balance_cents=50)  # so 0,50
    rich = make_camper(name="Rico", balance_cents=1000)
    snack = make_snack(price_cents=500)
    r = post_sale(
        items=[{"snack_id": snack["id"], "qty": 2}],  # total 1000
        allocations=[
            {"person_id": poor["id"], "amount_cents": 100},  # nao tem 1,00
            {"person_id": rich["id"], "amount_cents": 900},
        ],
    )
    assert r.status_code == 409
    # nada mudou para ninguem
    assert client.get(f"/people/{poor['id']}").json()["balance_cents"] == 50
    assert client.get(f"/people/{rich['id']}").json()["balance_cents"] == 1000
    assert client.get("/sales").json() == []


def test_sale_requires_operator(client, make_camper, make_snack):
    camper = make_camper(balance_cents=2000)
    snack = make_snack(price_cents=500)
    # sem operator_id -> 422 (validacao de schema)
    r = client.post(
        "/sales",
        json={
            "items": [{"snack_id": snack["id"], "qty": 1}],
            "allocations": [{"person_id": camper["id"], "amount_cents": 500}],
        },
    )
    assert r.status_code == 422
    # operator inexistente -> 404
    r2 = client.post(
        "/sales",
        json={
            "items": [{"snack_id": snack["id"], "qty": 1}],
            "allocations": [{"person_id": camper["id"], "amount_cents": 500}],
            "operator_id": 99999,
        },
    )
    assert r2.status_code == 404


def test_reverse_sale_restores_balances(client, make_camper, make_snack, post_sale, reverse_sale):
    camper = make_camper(balance_cents=2000)
    snack = make_snack(price_cents=500)
    sale = post_sale(
        items=[{"snack_id": snack["id"], "qty": 2}],
        allocations=[{"person_id": camper["id"], "amount_cents": 1000}],
    ).json()
    assert client.get(f"/people/{camper['id']}").json()["balance_cents"] == 1000

    r = reverse_sale(sale["id"])
    assert r.status_code == 201
    assert client.get(f"/people/{camper['id']}").json()["balance_cents"] == 2000

    # nao pode estornar duas vezes
    r2 = reverse_sale(sale["id"])
    assert r2.status_code == 400


def test_price_is_frozen_at_sale_time(client, make_camper, make_snack, post_sale):
    camper = make_camper(balance_cents=2000)
    snack = make_snack(price_cents=500)
    sale = post_sale(
        items=[{"snack_id": snack["id"], "qty": 1}],
        allocations=[{"person_id": camper["id"], "amount_cents": 500}],
    ).json()
    # muda o preco depois da venda
    client.patch(f"/snacks/{snack['id']}", json={"price_cents": 999})
    # a venda mantem o preco congelado
    got = client.get(f"/sales/{sale['id']}").json()
    assert got["items"][0]["unit_price_cents"] == 500


def test_snack_not_found(client, make_camper, post_sale):
    camper = make_camper(balance_cents=1000)
    r = post_sale(
        items=[{"snack_id": 9999, "qty": 1}],
        allocations=[{"person_id": camper["id"], "amount_cents": 0}],
    )
    assert r.status_code == 404
