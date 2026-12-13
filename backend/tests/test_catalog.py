from app.models import VendorStatus
from tests.conftest import auth, make_product, make_vendor


def product_body(category, **overrides):
    return {"name": "Amul Butter 100g", "category_id": category.id, "price": "56.00", "mrp": "60.00",
            "stock": 20, "description": "Fresh butter", **overrides}


def test_vendor_adds_edits_and_deletes_own_product(client, vendor_a, category):
    r = client.post("/api/vendor/products", json=product_body(category), headers=auth(vendor_a))
    assert r.status_code == 201
    product = r.json()
    assert product["stock"] == 20 and product["price"] == "56.00" and product["vendor"]["store_name"] == "Store A"

    r = client.put(f"/api/vendor/products/{product['id']}", json={"price": "54.50", "stock": 5}, headers=auth(vendor_a))
    assert r.json()["price"] == "54.50" and r.json()["stock"] == 5

    assert client.delete(f"/api/vendor/products/{product['id']}", headers=auth(vendor_a)).status_code == 204
    assert client.get(f"/api/products/{product['id']}").status_code == 404


def test_vendor_cannot_touch_another_vendors_product(client, vendor_a, vendor_b, category, db):
    product = make_product(db, vendor_a, category)
    r = client.put(f"/api/vendor/products/{product.id}", json={"price": "1.00"}, headers=auth(vendor_b))
    assert r.status_code == 403
    assert client.delete(f"/api/vendor/products/{product.id}", headers=auth(vendor_b)).status_code == 403


def test_pending_vendor_cannot_sell(client, db, category):
    pending = make_vendor(db, "p@test.dev", "Pending Store", status=VendorStatus.PENDING)
    r = client.post("/api/vendor/products", json=product_body(category), headers=auth(pending))
    assert r.status_code == 403
    assert r.json()["detail"] == "Your vendor account is not approved yet"


def test_product_validation(client, vendor_a, category):
    h = auth(vendor_a)
    assert client.post("/api/vendor/products", json=product_body(category, price="0"), headers=h).status_code == 422
    assert client.post("/api/vendor/products", json=product_body(category, stock=-1), headers=h).status_code == 422
    r = client.post("/api/vendor/products", json=product_body(category, mrp="10.00"), headers=h)
    assert r.status_code == 400 and "MRP" in r.json()["detail"]
    r = client.post("/api/vendor/products", json=product_body(category, category_id=999), headers=h)
    assert r.status_code == 400


def test_public_catalogue_search_filter_and_sort(client, db, vendor_a, vendor_b, category):
    from app.models import Category
    snacks = Category(name="Snacks", slug="snacks")
    db.add(snacks)
    db.commit()
    make_product(db, vendor_a, category, "Amul Milk 500ml", "32.00")
    make_product(db, vendor_b, category, "Amul Butter 100g", "56.00")
    make_product(db, vendor_b, snacks, "Maggi Noodles 70g", "14.00")
    make_product(db, vendor_a, category, "Hidden product", "10.00", active=False)
    pending = make_vendor(db, "p@test.dev", "Pending", status=VendorStatus.PENDING)
    make_product(db, pending, category, "Not approved yet", "5.00")

    names = lambda r: [p["name"] for p in r.json()]  # noqa: E731
    assert names(client.get("/api/products?sort=price_asc")) == ["Maggi Noodles 70g", "Amul Milk 500ml", "Amul Butter 100g"]
    assert names(client.get("/api/products?q=amul&sort=price_desc")) == ["Amul Butter 100g", "Amul Milk 500ml"]
    assert names(client.get("/api/products?category=snacks")) == ["Maggi Noodles 70g"]
    assert names(client.get("/api/products?min_price=20&max_price=40")) == ["Amul Milk 500ml"]
    assert client.get("/api/products?min_price=50&max_price=10").status_code == 400


def test_admin_manages_categories_and_products(client, admin, vendor_a, category, db):
    h = auth(admin)
    r = client.post("/api/admin/categories", json={"name": "Fruits & Vegetables"}, headers=h)
    assert r.status_code == 201 and r.json()["slug"] == "fruits-vegetables"
    assert client.post("/api/admin/categories", json={"name": "fruits & vegetables"}, headers=h).status_code == 409

    product = make_product(db, vendor_a, category)
    assert client.delete(f"/api/admin/categories/{category.id}", headers=h).status_code == 409
    r = client.put(f"/api/admin/products/{product.id}", json={"is_active": False}, headers=h)
    assert r.json()["is_active"] is False
    assert len(client.get("/api/admin/products", headers=h).json()) == 1
    assert client.delete(f"/api/admin/products/{product.id}", headers=h).status_code == 204
    assert client.delete(f"/api/admin/categories/{category.id}", headers=h).status_code == 204
