import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import get_db
from app.main import app
from app.models.catalog import Base

# ---------------------------------------------------------------------------
# In-memory SQLite test DB fixture
# ---------------------------------------------------------------------------

TEST_DATABASE_URL = "sqlite:///:memory:"

# StaticPool keeps one persistent connection so the in-memory DB survives
# across the fixture setup and the actual test request.
engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


# ---------------------------------------------------------------------------
# Helper: create a category
# ---------------------------------------------------------------------------

def make_category(name="Dairy", slug="dairy", parent_id=None, image_url=None):
    payload = {"name": name, "slug": slug}
    if parent_id is not None:
        payload["parent_id"] = parent_id
    if image_url is not None:
        payload["image_url"] = image_url
    return client.post("/catalog/categories", json=payload)


# ---------------------------------------------------------------------------
# Helper: create a product
# ---------------------------------------------------------------------------

def make_product(category_id, name="Milk", sku="MILK-001", price=50.0, mrp=60.0, brand="Amul"):
    return client.post("/catalog/products", json={
        "name": name,
        "sku": sku,
        "category_id": category_id,
        "price": price,
        "mrp": mrp,
        "brand": brand,
        "unit": "500ml",
        "images": ["http://example.com/milk.jpg"],
    })


# ===========================================================================
# Category tests
# ===========================================================================

class TestCategories:
    def test_create_category(self):
        r = make_category()
        assert r.status_code == 201
        data = r.json()
        assert data["name"] == "Dairy"
        assert data["slug"] == "dairy"
        assert data["is_active"] is True
        assert data["parent_id"] is None

    def test_create_subcategory(self):
        parent = make_category().json()
        child = make_category(name="Milk", slug="milk", parent_id=parent["id"]).json()
        assert child["parent_id"] == parent["id"]

    def test_list_root_categories(self):
        make_category(name="Dairy", slug="dairy")
        make_category(name="Bakery", slug="bakery")
        r = client.get("/catalog/categories")
        assert r.status_code == 200
        slugs = [c["slug"] for c in r.json()]
        assert "dairy" in slugs
        assert "bakery" in slugs

    def test_list_categories_by_parent(self):
        parent = make_category().json()
        make_category(name="Milk", slug="milk", parent_id=parent["id"])
        make_category(name="Curd", slug="curd", parent_id=parent["id"])
        r = client.get(f"/catalog/categories?parent_id={parent['id']}")
        assert r.status_code == 200
        assert len(r.json()) == 2

    def test_get_category_with_children(self):
        parent = make_category().json()
        make_category(name="Milk", slug="milk", parent_id=parent["id"])
        r = client.get(f"/catalog/categories/{parent['id']}")
        assert r.status_code == 200
        data = r.json()
        assert len(data["children"]) == 1
        assert data["children"][0]["slug"] == "milk"

    def test_get_category_not_found(self):
        r = client.get("/catalog/categories/9999")
        assert r.status_code == 404

    def test_update_category(self):
        cat = make_category().json()
        r = client.put(f"/catalog/categories/{cat['id']}", json={"name": "Fresh Dairy"})
        assert r.status_code == 200
        assert r.json()["name"] == "Fresh Dairy"

    def test_delete_category_soft(self):
        cat = make_category().json()
        r = client.delete(f"/catalog/categories/{cat['id']}")
        assert r.status_code == 204
        # Should be gone from listing
        r2 = client.get("/catalog/categories")
        slugs = [c["slug"] for c in r2.json()]
        assert "dairy" not in slugs

    def test_delete_category_not_found(self):
        r = client.delete("/catalog/categories/9999")
        assert r.status_code == 404


# ===========================================================================
# Product tests
# ===========================================================================

class TestProducts:
    def _category_id(self):
        return make_category().json()["id"]

    def test_create_product(self):
        cat_id = self._category_id()
        r = make_product(cat_id)
        assert r.status_code == 201
        data = r.json()
        assert data["name"] == "Milk"
        assert data["sku"] == "MILK-001"
        assert data["images"] == ["http://example.com/milk.jpg"]
        assert data["discount_pct"] == pytest.approx(16.67, abs=0.01)

    def test_create_product_creates_inventory(self):
        cat_id = self._category_id()
        product = make_product(cat_id).json()
        r = client.get(f"/catalog/products/{product['id']}/inventory")
        assert r.status_code == 200
        assert r.json()["stock_quantity"] == 0

    def test_list_products(self):
        cat_id = self._category_id()
        make_product(cat_id, name="Milk", sku="P1")
        make_product(cat_id, name="Curd", sku="P2")
        r = client.get("/catalog/products")
        assert r.status_code == 200
        assert len(r.json()) == 2

    def test_list_products_pagination(self):
        cat_id = self._category_id()
        for i in range(5):
            make_product(cat_id, name=f"Item{i}", sku=f"SKU-{i}")
        r = client.get("/catalog/products?skip=2&limit=2")
        assert r.status_code == 200
        assert len(r.json()) == 2

    def test_get_product_with_inventory(self):
        cat_id = self._category_id()
        product = make_product(cat_id).json()
        r = client.get(f"/catalog/products/{product['id']}")
        assert r.status_code == 200
        data = r.json()
        assert "inventory" in data
        assert data["inventory"]["stock_quantity"] == 0

    def test_get_product_not_found(self):
        r = client.get("/catalog/products/9999")
        assert r.status_code == 404

    def test_update_product(self):
        cat_id = self._category_id()
        product = make_product(cat_id).json()
        r = client.put(f"/catalog/products/{product['id']}", json={"price": 45.0})
        assert r.status_code == 200
        assert r.json()["price"] == 45.0

    def test_delete_product_soft(self):
        cat_id = self._category_id()
        product = make_product(cat_id).json()
        r = client.delete(f"/catalog/products/{product['id']}")
        assert r.status_code == 204
        r2 = client.get(f"/catalog/products/{product['id']}")
        assert r2.status_code == 404

    def test_discount_pct_calculation(self):
        cat_id = self._category_id()
        r = make_product(cat_id, price=80.0, mrp=100.0)
        assert r.json()["discount_pct"] == 20.0


# ===========================================================================
# Inventory tests
# ===========================================================================

class TestInventory:
    def _product_id(self):
        cat_id = make_category(slug="inv-cat").json()["id"]
        return make_product(cat_id, sku="INV-SKU").json()["id"]

    def test_get_inventory(self):
        pid = self._product_id()
        r = client.get(f"/catalog/products/{pid}/inventory")
        assert r.status_code == 200
        data = r.json()
        assert data["stock_quantity"] == 0
        assert data["low_stock_threshold"] == 10
        assert data["is_low_stock"] is True  # 0 <= 10

    def test_set_stock(self):
        pid = self._product_id()
        r = client.put(f"/catalog/products/{pid}/inventory", json={"stock_quantity": 100})
        assert r.status_code == 200
        assert r.json()["stock_quantity"] == 100
        assert r.json()["is_low_stock"] is False

    def test_set_low_stock_threshold(self):
        pid = self._product_id()
        client.put(f"/catalog/products/{pid}/inventory", json={"stock_quantity": 5, "low_stock_threshold": 5})
        r = client.get(f"/catalog/products/{pid}/inventory")
        assert r.json()["is_low_stock"] is True  # 5 <= 5

    def test_adjust_inventory_positive(self):
        pid = self._product_id()
        client.put(f"/catalog/products/{pid}/inventory", json={"stock_quantity": 50})
        r = client.post(f"/catalog/products/{pid}/inventory/adjust", json={"delta": 20})
        assert r.status_code == 200
        assert r.json()["stock_quantity"] == 70

    def test_adjust_inventory_negative(self):
        pid = self._product_id()
        client.put(f"/catalog/products/{pid}/inventory", json={"stock_quantity": 50})
        r = client.post(f"/catalog/products/{pid}/inventory/adjust", json={"delta": -30})
        assert r.json()["stock_quantity"] == 20

    def test_adjust_inventory_clamped_at_zero(self):
        pid = self._product_id()
        client.put(f"/catalog/products/{pid}/inventory", json={"stock_quantity": 5})
        r = client.post(f"/catalog/products/{pid}/inventory/adjust", json={"delta": -100})
        assert r.json()["stock_quantity"] == 0

    def test_warehouse_location(self):
        pid = self._product_id()
        r = client.put(f"/catalog/products/{pid}/inventory", json={"warehouse_location": "A1-B2"})
        assert r.json()["warehouse_location"] == "A1-B2"


# ===========================================================================
# Search tests
# ===========================================================================

class TestSearch:
    @pytest.fixture(autouse=True)
    def seed(self):
        dairy = make_category(name="Dairy", slug="search-dairy").json()
        milk = make_category(name="Milk", slug="search-milk", parent_id=dairy["id"]).json()
        bakery = make_category(name="Bakery", slug="search-bakery").json()

        p1 = make_product(dairy["id"], name="Fresh Milk", sku="S1", price=40, mrp=50, brand="Amul").json()
        p2 = make_product(milk["id"], name="Toned Milk", sku="S2", price=35, mrp=45, brand="Mother Dairy").json()
        p3 = make_product(bakery["id"], name="White Bread", sku="S3", price=30, mrp=35, brand="Britannia").json()

        # Set stock for p1 and p3; p2 stays at 0
        client.put(f"/catalog/products/{p1['id']}/inventory", json={"stock_quantity": 100})
        client.put(f"/catalog/products/{p3['id']}/inventory", json={"stock_quantity": 50})

        self.dairy_id = dairy["id"]
        self.bakery_id = bakery["id"]

    def test_search_by_name(self):
        r = client.get("/catalog/search?q=milk")
        assert r.status_code == 200
        names = [p["name"] for p in r.json()]
        assert "Fresh Milk" in names
        assert "Toned Milk" in names
        assert "White Bread" not in names

    def test_search_by_category_includes_subcategories(self):
        # Searching by dairy should return both Fresh Milk (dairy) and Toned Milk (milk subcategory)
        r = client.get(f"/catalog/search?category_id={self.dairy_id}")
        names = [p["name"] for p in r.json()]
        assert "Fresh Milk" in names
        assert "Toned Milk" in names
        assert "White Bread" not in names

    def test_search_by_brand(self):
        r = client.get("/catalog/search?brand=Britannia")
        assert len(r.json()) == 1
        assert r.json()[0]["name"] == "White Bread"

    def test_search_by_price_range(self):
        r = client.get("/catalog/search?min_price=36&max_price=45")
        names = [p["name"] for p in r.json()]
        assert "Fresh Milk" in names
        assert "Toned Milk" not in names  # price=35 is below min_price=36
        assert "White Bread" not in names  # price=30 is below

    def test_search_in_stock(self):
        r = client.get("/catalog/search?in_stock=true")
        names = [p["name"] for p in r.json()]
        assert "Fresh Milk" in names
        assert "White Bread" in names
        assert "Toned Milk" not in names  # stock=0

    def test_search_out_of_stock(self):
        r = client.get("/catalog/search?in_stock=false")
        names = [p["name"] for p in r.json()]
        assert "Toned Milk" in names
        assert "Fresh Milk" not in names

    def test_search_pagination(self):
        r = client.get("/catalog/search?limit=1")
        assert len(r.json()) == 1

    def test_search_no_filters_returns_all(self):
        r = client.get("/catalog/search")
        assert len(r.json()) == 3
