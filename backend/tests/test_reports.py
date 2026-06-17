"""Testes de dashboard, auditoria e relatorio de encerramento."""


def test_audit_ok_after_operations(client, make_camper, make_staff, make_snack, post_sale):
    camper = make_camper(balance_cents=2000)
    staff = make_staff()
    snack = make_snack(price_cents=500)
    post_sale(
        items=[{"snack_id": snack["id"], "qty": 1}],
        allocations=[{"person_id": camper["id"], "amount_cents": 500}],
    )
    post_sale(
        items=[{"snack_id": snack["id"], "qty": 1}],
        allocations=[{"person_id": staff["id"], "amount_cents": 500}],
    )
    audit = client.get("/admin/audit").json()
    assert audit["ok"] is True
    assert audit["mismatches"] == []


def test_dashboard_numbers(client, make_camper, make_snack, post_sale):
    c1 = make_camper(name="A", balance_cents=2000)
    snack = make_snack(price_cents=500)
    post_sale(
        items=[{"snack_id": snack["id"], "qty": 2}],
        allocations=[{"person_id": c1["id"], "amount_cents": 1000}],
    )
    dash = client.get("/reports/dashboard").json()
    assert dash["total_deposits_cents"] == 2000
    assert dash["total_purchases_cents"] == 1000
    assert dash["campers_retained_cents"] == 1000
    assert dash["top_snacks"][0]["qty"] == 2


def test_dashboard_excludes_reversed_sales(client, make_camper, make_snack, post_sale, reverse_sale):
    c1 = make_camper(balance_cents=2000)
    snack = make_snack(price_cents=500)
    sale = post_sale(
        items=[{"snack_id": snack["id"], "qty": 2}],
        allocations=[{"person_id": c1["id"], "amount_cents": 1000}],
    ).json()
    reverse_sale(sale["id"])
    dash = client.get("/reports/dashboard").json()
    assert dash["total_purchases_cents"] == 0
    assert dash["top_snacks"] == []


def test_closing_report(client, make_camper, make_staff, make_snack, post_sale):
    refund = make_camper(name="Devolver", balance_cents=1000)
    offering = make_camper(name="Oferta", balance_cents=500)
    undecided = make_camper(name="Indefinido", balance_cents=300)
    staff = make_staff(name="Tio")
    snack = make_snack(price_cents=500)

    # staff fica devendo
    post_sale(
        items=[{"snack_id": snack["id"], "qty": 1}],
        allocations=[{"person_id": staff["id"], "amount_cents": 500}],
    )

    client.patch(f"/people/{refund['id']}/disposition", json={"final_disposition": "refund"})
    client.patch(f"/people/{offering['id']}/disposition", json={"final_disposition": "offering"})

    report = client.get("/reports/closing").json()
    assert report["total_to_refund_cents"] == 1000
    assert report["total_offering_cents"] == 500
    assert report["total_undecided_cents"] == 300
    assert report["total_staff_debt_cents"] == 500
    assert len(report["staff"]) == 1
    assert report["staff"][0]["debt_cents"] == 500


def test_disposition_only_for_campers(client, make_staff):
    staff = make_staff()
    r = client.patch(
        f"/people/{staff['id']}/disposition", json={"final_disposition": "refund"}
    )
    assert r.status_code == 400


def test_setup_status_flow(client, make_snack):
    # antes de qualquer operador -> precisa de setup
    s0 = client.get("/setup").json()
    assert s0["needs_setup"] is True
    assert s0["operators"] == 0

    # cria operador (1a inicializacao) -> nao precisa mais
    client.post("/operators", json={"name": "Primeiro Adm"})
    make_snack()
    s1 = client.get("/setup").json()
    assert s1["needs_setup"] is False
    assert s1["operators"] == 1
    assert s1["snacks"] == 1
