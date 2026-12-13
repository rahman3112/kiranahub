from tests.conftest import auth, make_user


def test_customer_can_register_and_login(client):
    r = client.post("/api/auth/register", json={"name": "Asha", "email": "Asha@X.com", "password": "secret1"})
    assert r.status_code == 201
    assert r.json()["user"]["role"] == "customer"
    assert r.json()["user"]["email"] == "asha@x.com"

    login = client.post("/api/auth/login", json={"email": "asha@x.com", "password": "secret1"})
    assert login.status_code == 200
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {login.json()['access_token']}"})
    assert me.json()["name"] == "Asha"


def test_vendor_registration_starts_pending(client):
    r = client.post("/api/auth/register-vendor", json={
        "name": "Ravi", "email": "ravi@x.com", "password": "secret1", "store_name": "Ravi Stores"})
    assert r.status_code == 201
    assert r.json()["user"]["role"] == "vendor"
    assert r.json()["user"]["vendor"]["status"] == "pending"


def test_duplicate_email_and_store_name_are_rejected(client):
    body = {"name": "A", "email": "a@x.com", "password": "secret1", "store_name": "Shop"}
    client.post("/api/auth/register-vendor", json=body)
    assert client.post("/api/auth/register", json=body).status_code == 409
    other = {**body, "email": "b@x.com"}
    r = client.post("/api/auth/register-vendor", json=other)
    assert r.status_code == 409
    assert r.json()["detail"] == "Store name is already taken"


def test_wrong_password_and_missing_token(client, db):
    make_user(db, "u@x.com")
    assert client.post("/api/auth/login", json={"email": "u@x.com", "password": "nope"}).status_code == 401
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer junk"}).status_code == 401


def test_input_validation(client):
    r = client.post("/api/auth/register", json={"name": "", "email": "bad", "password": "1"})
    assert r.status_code == 422


def test_roles_are_enforced(client, customer):
    assert client.get("/api/admin/vendors", headers=auth(customer)).status_code == 403
    assert client.get("/api/vendor/products", headers=auth(customer)).status_code == 403
