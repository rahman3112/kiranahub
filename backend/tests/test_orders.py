from decimal import Decimal

from app.models import Inventory, Product
from app.services.orders import split_commission
from tests.conftest import auth, make_product

ADDRESS = "Flat 4, Road 2, Banjara Hills, Hyderabad"


def checkout(client, user, items, method="cod"):
    return client.post("/api/orders", json={"items": items, "shipping_address": ADDRESS, "payment_method": method},
                       headers=auth(user))


def stock(db, product_id):
    db.expire_all()
    return db.get(Product, product_id).inventory.quantity


def test_order_is_split_per_vendor_with_commissions(client, db, customer, vendor_a, vendor_b, category):
    milk = make_product(db, vendor_a, category, "Milk", "30.00", stock=10)
    butter = make_product(db, vendor_b, category, "Butter", "55.50", stock=10)

    r = checkout(client, customer, [{"product_id": milk.id, "quantity": 2},
                                    {"product_id": butter.id, "quantity": 1},
                                    {"product_id": milk.id, "quantity": 1}])
    assert r.status_code == 201
    order = r.json()
    assert order["total_amount"] == "145.50"
    assert order["payment"] == {"amount": "145.50", "method": "cod", "status": "pending"}
    parts = {vo["vendor"]["store_name"]: vo for vo in order["vendor_orders"]}
    assert parts["Store A"]["subtotal"] == "90.00" and parts["Store A"]["items"][0]["quantity"] == 3
    assert parts["Store A"]["commission"]["commission_amount"] == "9.00"
    assert parts["Store A"]["commission"]["payout_amount"] == "81.00"
    assert parts["Store B"]["commission"]["commission_amount"] == "8.33"   # 15% of 55.50, rounded
    assert parts["Store B"]["commission"]["payout_amount"] == "47.17"
    assert stock(db, milk.id) == 7 and stock(db, butter.id) == 9


def test_commission_and_payout_always_add_up():
    for gross in ("0.01", "55.50", "999.99", "123.45"):
        c, p = split_commission(Decimal(gross), Decimal("0.15"))
        assert c + p == Decimal(gross)


def test_not_enough_stock_rejects_whole_order_and_keeps_stock(client, db, customer, vendor_a, category):
    a = make_product(db, vendor_a, category, "A", stock=5)
    b = make_product(db, vendor_a, category, "B", stock=1)
    r = checkout(client, customer, [{"product_id": a.id, "quantity": 2}, {"product_id": b.id, "quantity": 2}])
    assert r.status_code == 400
    assert r.json()["detail"] == "Only 1 left of 'B'"
    assert stock(db, a.id) == 5 and stock(db, b.id) == 1


def test_unavailable_products_and_bad_input(client, db, customer, vendor_a, category):
    hidden = make_product(db, vendor_a, category, "Hidden", active=False)
    assert checkout(client, customer, [{"product_id": hidden.id, "quantity": 1}]).status_code == 400
    assert checkout(client, customer, [{"product_id": 999, "quantity": 1}]).status_code == 400
    assert checkout(client, customer, [{"product_id": hidden.id, "quantity": 0}]).status_code == 422
    assert checkout(client, customer, []).status_code == 422


def test_only_customers_can_order(client, db, vendor_a, category):
    p = make_product(db, vendor_a, category)
    assert checkout(client, vendor_a, [{"product_id": p.id, "quantity": 1}]).status_code == 403


def test_customer_sees_only_own_orders(client, db, customer, vendor_a, category):
    from tests.conftest import make_user
    other = make_user(db, "other@test.dev")
    p = make_product(db, vendor_a, category)
    order_id = checkout(client, customer, [{"product_id": p.id, "quantity": 1}], "mock_online").json()["id"]
    assert client.get("/api/orders/me", headers=auth(customer)).json()[0]["payment"]["status"] == "paid"
    assert client.get("/api/orders/me", headers=auth(other)).json() == []
    assert client.get(f"/api/orders/{order_id}", headers=auth(other)).status_code == 404
    assert client.get(f"/api/orders/{order_id}", headers=auth(customer)).status_code == 200


def place(client, db, customer, vendor, category, qty=2):
    p = make_product(db, vendor, category, stock=10)
    order = checkout(client, customer, [{"product_id": p.id, "quantity": qty}]).json()
    return p, order["vendor_orders"][0]["id"]


def test_vendor_moves_order_through_statuses(client, db, customer, vendor_a, vendor_b, category):
    _, vo_id = place(client, db, customer, vendor_a, category)
    h = auth(vendor_a)
    listed = client.get("/api/vendor/orders", headers=h).json()
    assert listed[0]["customer_name"] == customer.name and listed[0]["shipping_address"] == ADDRESS

    assert client.patch(f"/api/vendor/orders/{vo_id}", json={"status": "delivered"}, headers=h).status_code == 400
    for status in ("accepted", "shipped", "delivered"):
        r = client.patch(f"/api/vendor/orders/{vo_id}", json={"status": status}, headers=h)
        assert r.status_code == 200 and r.json()["status"] == status
    assert client.patch(f"/api/vendor/orders/{vo_id}", json={"status": "cancelled"}, headers=h).status_code == 400
    assert client.patch(f"/api/vendor/orders/{vo_id}", json={"status": "accepted"}, headers=auth(vendor_b)).status_code == 403
    assert client.get("/api/vendor/orders", headers=auth(vendor_b)).json() == []


def test_cancelling_returns_stock_and_voids_payout(client, db, customer, vendor_a, category):
    product, vo_id = place(client, db, customer, vendor_a, category, qty=3)
    assert stock(db, product.id) == 7
    r = client.patch(f"/api/vendor/orders/{vo_id}", json={"status": "cancelled"}, headers=auth(vendor_a))
    assert r.json()["commission"]["settlement_status"] == "void"
    assert stock(db, product.id) == 10


def test_admin_settles_delivered_orders_only(client, db, admin, customer, vendor_a, category):
    _, delivered = place(client, db, customer, vendor_a, category)
    place(client, db, customer, vendor_a, category)  # still 'placed'
    for status in ("accepted", "shipped", "delivered"):
        client.patch(f"/api/vendor/orders/{delivered}", json={"status": status}, headers=auth(vendor_a))

    h = auth(admin)
    summary = client.get("/api/admin/settlements", headers=h).json()[0]
    assert summary == {"vendor_id": vendor_a.vendor.id, "store_name": "Store A", "gross": "120.00",
                       "commission": "12.00", "payout_pending": "108.00", "payout_settled": "0.00"}
    r = client.post(f"/api/admin/settlements/{vendor_a.vendor.id}", json={}, headers=h)
    assert r.json() == {"vendor_id": vendor_a.vendor.id, "settled_count": 1, "amount_paid": "54.00"}
    assert client.post(f"/api/admin/settlements/{vendor_a.vendor.id}", headers=h).status_code == 400
    assert client.post("/api/admin/settlements/999", headers=h).status_code == 404
    earnings = client.get("/api/vendor/earnings", headers=auth(vendor_a)).json()
    assert sorted(e["settlement_status"] for e in earnings) == ["pending", "settled"]
    assert len(client.get("/api/admin/orders", headers=h).json()) == 2
    assert len(client.get("/api/admin/commissions", headers=h).json()) == 2


def test_admin_approves_and_rejects_vendors(client, db, admin):
    client.post("/api/auth/register-vendor", json={"name": "K", "email": "k@x.com", "password": "secret1",
                                                   "store_name": "Organic Roots"})
    h = auth(admin)
    vendors = client.get("/api/admin/vendors", headers=h).json()
    assert vendors[0]["status"] == "pending" and vendors[0]["owner_email"] == "k@x.com"
    r = client.patch(f"/api/admin/vendors/{vendors[0]['id']}", json={"status": "approved"}, headers=h)
    assert r.json()["status"] == "approved"
    assert client.patch("/api/admin/vendors/999", json={"status": "approved"}, headers=h).status_code == 404
    assert client.patch(f"/api/admin/vendors/{vendors[0]['id']}", json={"status": "maybe"}, headers=h).status_code == 422


def test_deleting_an_ordered_product_hides_it_instead(client, db, customer, vendor_a, category):
    product, _ = place(client, db, customer, vendor_a, category)
    assert client.delete(f"/api/vendor/products/{product.id}", headers=auth(vendor_a)).status_code == 204
    db.expire_all()
    assert db.get(Product, product.id).is_active is False
    assert db.query(Inventory).count() == 1
