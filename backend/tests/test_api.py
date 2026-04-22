"""
BulkBasket - Test Suite
Run: pytest tests/ -v --cov=app
"""

import pytest
import json
from app import create_app, db as _db
from app.models import User, Category, Product, Inventory, UserRole
from werkzeug.security import generate_password_hash


@pytest.fixture(scope="session")
def app():
    """Create test application."""
    app = create_app("testing")
    with app.app_context():
        _db.create_all()
        _seed_test_data()
        yield app
        _db.drop_all()


def _seed_test_data():
    admin = User(email="admin@test.com",
                 password_hash=generate_password_hash("admin123"),
                 first_name="Admin", last_name="User",
                 role=UserRole.ADMIN, is_active=True)
    buyer = User(email="buyer@test.com",
                 password_hash=generate_password_hash("buyer123"),
                 first_name="Test", last_name="Buyer",
                 role=UserRole.BUYER, is_active=True)
    _db.session.add_all([admin, buyer])
    _db.session.flush()

    from app.models import Business
    biz = Business(owner_id=buyer.id, name="Test Business", business_type="Retailer")
    _db.session.add(biz)

    cat = Category(name="Vegetables", slug="vegetables")
    _db.session.add(cat)
    _db.session.flush()

    prod = Product(name="Tomatoes", slug="tomatoes", category_id=cat.id,
                   unit="kg", min_order_qty=1, base_price=35.0, tax_rate=5)
    _db.session.add(prod)
    _db.session.flush()

    inv = Inventory(product_id=prod.id, total_stock=500, reorder_level=10)
    _db.session.add(inv)
    _db.session.commit()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def buyer_token(client):
    resp = client.post("/api/auth/login",
                       json={"email": "buyer@test.com", "password": "buyer123"})
    return resp.get_json()["access_token"]


@pytest.fixture()
def admin_token(client):
    resp = client.post("/api/auth/login",
                       json={"email": "admin@test.com", "password": "admin123"})
    return resp.get_json()["access_token"]


# ─── Auth Tests ───────────────────────────────────────────────


class TestAuth:
    def test_login_success(self, client):
        r = client.post("/api/auth/login",
                        json={"email": "buyer@test.com", "password": "buyer123"})
        assert r.status_code == 200
        data = r.get_json()
        assert "access_token" in data
        assert data["user"]["email"] == "buyer@test.com"

    def test_login_wrong_password(self, client):
        r = client.post("/api/auth/login",
                        json={"email": "buyer@test.com", "password": "wrong"})
        assert r.status_code == 401

    def test_register_new_user(self, client):
        r = client.post("/api/auth/register", json={
            "email": "new@company.com", "password": "New@1234",
            "first_name": "New", "last_name": "User",
            "business_name": "New Company",
        })
        assert r.status_code == 201
        assert "access_token" in r.get_json()

    def test_register_duplicate_email(self, client):
        r = client.post("/api/auth/register", json={
            "email": "buyer@test.com", "password": "Test@123",
            "first_name": "Dup", "last_name": "User", "business_name": "Dup Corp",
        })
        assert r.status_code == 409

    def test_profile_requires_auth(self, client):
        r = client.get("/api/auth/profile")
        assert r.status_code == 401

    def test_get_profile(self, client, buyer_token):
        r = client.get("/api/auth/profile",
                       headers={"Authorization": f"Bearer {buyer_token}"})
        assert r.status_code == 200
        assert r.get_json()["user"]["email"] == "buyer@test.com"


# ─── Products Tests ───────────────────────────────────────────


class TestProducts:
    def test_list_products_public(self, client):
        r = client.get("/api/products/")
        assert r.status_code == 200
        data = r.get_json()
        assert "products" in data
        assert "total" in data

    def test_search_products(self, client):
        r = client.get("/api/products/?search=Tomatoes")
        data = r.get_json()
        assert len(data["products"]) >= 1
        assert any("Tomatoes" in p["name"] for p in data["products"])

    def test_filter_by_category(self, client):
        r = client.get("/api/products/?category=vegetables")
        data = r.get_json()
        assert data["total"] >= 1

    def test_price_check(self, client):
        r = client.get("/api/products/price-check?product_id=1&qty=50")
        assert r.status_code == 200
        data = r.get_json()
        assert "unit_price" in data
        assert "subtotal" in data

    def test_list_categories(self, client):
        r = client.get("/api/products/categories")
        assert r.status_code == 200
        assert isinstance(r.get_json(), list)


# ─── Cart Tests ───────────────────────────────────────────────


class TestCart:
    def test_get_empty_cart(self, client, buyer_token):
        r = client.get("/api/cart/",
                       headers={"Authorization": f"Bearer {buyer_token}"})
        assert r.status_code == 200
        assert r.get_json()["item_count"] == 0

    def test_add_to_cart(self, client, buyer_token):
        r = client.post("/api/cart/",
                        json={"product_id": 1, "quantity": 10},
                        headers={"Authorization": f"Bearer {buyer_token}"})
        assert r.status_code == 200

    def test_cart_has_items(self, client, buyer_token):
        client.post("/api/cart/",
                    json={"product_id": 1, "quantity": 50},
                    headers={"Authorization": f"Bearer {buyer_token}"})
        r = client.get("/api/cart/",
                       headers={"Authorization": f"Bearer {buyer_token}"})
        data = r.get_json()
        assert data["item_count"] >= 1
        assert data["grand_total"] > 0

    def test_clear_cart(self, client, buyer_token):
        r = client.delete("/api/cart/clear",
                          headers={"Authorization": f"Bearer {buyer_token}"})
        assert r.status_code == 200


# ─── Orders Tests ─────────────────────────────────────────────


class TestOrders:
    def test_list_orders_requires_auth(self, client):
        r = client.get("/api/orders/")
        assert r.status_code == 401

    def test_order_flow(self, client, buyer_token):
        # Add to cart
        client.post("/api/cart/",
                    json={"product_id": 1, "quantity": 50},
                    headers={"Authorization": f"Bearer {buyer_token}"})
        # Place order
        r = client.post("/api/orders/",
                        json={"delivery_address": "123 Test Street, Chennai"},
                        headers={"Authorization": f"Bearer {buyer_token}"})
        assert r.status_code == 201
        data = r.get_json()
        assert "order_number" in data
        assert data["order_number"].startswith("BB-")
        assert len(data["items"]) >= 1

    def test_list_orders(self, client, buyer_token):
        r = client.get("/api/orders/",
                       headers={"Authorization": f"Bearer {buyer_token}"})
        assert r.status_code == 200
        assert "orders" in r.get_json()


# ─── Admin Tests ──────────────────────────────────────────────


class TestAdmin:
    def test_dashboard_requires_admin(self, client, buyer_token):
        r = client.get("/api/admin/dashboard",
                       headers={"Authorization": f"Bearer {buyer_token}"})
        assert r.status_code == 403

    def test_admin_dashboard(self, client, admin_token):
        r = client.get("/api/admin/dashboard",
                       headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200
        data = r.get_json()
        assert "total_orders" in data
        assert "total_revenue" in data

    def test_admin_list_users(self, client, admin_token):
        r = client.get("/api/admin/users",
                       headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200
        assert len(r.get_json()["users"]) >= 2


# ─── Health Tests ─────────────────────────────────────────────


class TestHealth:
    def test_liveness(self, client):
        r = client.get("/api/health/")
        assert r.status_code == 200
        assert r.get_json()["status"] == "ok"

    def test_readiness(self, client):
        r = client.get("/api/health/ready")
        assert r.status_code == 200
        assert r.get_json()["status"] == "ready"
