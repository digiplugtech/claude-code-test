import json
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.db import get_db
from app.services import catalog as svc

router = APIRouter(prefix="/catalog", tags=["catalog"])


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------

class CategoryCreate(BaseModel):
    name: str
    slug: str
    image_url: Optional[str] = None
    parent_id: Optional[int] = None


class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    slug: Optional[str] = None
    image_url: Optional[str] = None
    parent_id: Optional[int] = None


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    image_url: Optional[str]
    parent_id: Optional[int]
    is_active: bool


class CategoryWithChildrenOut(CategoryOut):
    children: List[CategoryOut] = []


class ProductCreate(BaseModel):
    name: str
    sku: str
    category_id: int
    price: float
    mrp: float
    description: Optional[str] = None
    brand: Optional[str] = None
    unit: Optional[str] = None
    weight_grams: Optional[int] = None
    images: Optional[List[str]] = None


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    category_id: Optional[int] = None
    price: Optional[float] = None
    mrp: Optional[float] = None
    brand: Optional[str] = None
    unit: Optional[str] = None
    weight_grams: Optional[int] = None
    images: Optional[List[str]] = None


class InventoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_id: int
    stock_quantity: int
    low_stock_threshold: int
    warehouse_location: Optional[str]
    is_low_stock: bool


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    sku: str
    description: Optional[str]
    category_id: int
    price: float
    mrp: float
    discount_pct: float
    brand: Optional[str]
    unit: Optional[str]
    weight_grams: Optional[int]
    images: List[str]
    is_active: bool


class ProductWithInventoryOut(ProductOut):
    inventory: Optional[InventoryOut] = None


class InventoryUpdate(BaseModel):
    stock_quantity: Optional[int] = None
    low_stock_threshold: Optional[int] = None
    warehouse_location: Optional[str] = None


class InventoryAdjust(BaseModel):
    delta: int


# ---------------------------------------------------------------------------
# Serialization helpers
# ---------------------------------------------------------------------------

def _serialize_product(product) -> dict:
    images = []
    if product.images_json:
        try:
            images = json.loads(product.images_json)
        except (json.JSONDecodeError, TypeError):
            images = []
    discount_pct = 0.0
    if product.mrp and product.mrp > 0:
        discount_pct = round((product.mrp - product.price) / product.mrp * 100, 2)
    return {
        "id": product.id,
        "name": product.name,
        "sku": product.sku,
        "description": product.description,
        "category_id": product.category_id,
        "price": product.price,
        "mrp": product.mrp,
        "discount_pct": discount_pct,
        "brand": product.brand,
        "unit": product.unit,
        "weight_grams": product.weight_grams,
        "images": images,
        "is_active": product.is_active,
    }


def _serialize_inventory(inv) -> dict:
    return {
        "product_id": inv.product_id,
        "stock_quantity": inv.stock_quantity,
        "low_stock_threshold": inv.low_stock_threshold,
        "warehouse_location": inv.warehouse_location,
        "is_low_stock": inv.stock_quantity <= inv.low_stock_threshold,
    }


# ---------------------------------------------------------------------------
# Category endpoints
# ---------------------------------------------------------------------------

@router.get("/categories", response_model=List[CategoryOut])
def list_categories(parent_id: Optional[int] = None, db: Session = Depends(get_db)):
    return svc.get_categories(db, parent_id=parent_id)


@router.post("/categories", response_model=CategoryOut, status_code=201)
def create_category(body: CategoryCreate, db: Session = Depends(get_db)):
    return svc.create_category(db, **body.model_dump())


@router.get("/categories/{category_id}", response_model=CategoryWithChildrenOut)
def get_category(category_id: int, db: Session = Depends(get_db)):
    category = svc.get_category(db, category_id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    return category


@router.put("/categories/{category_id}", response_model=CategoryOut)
def update_category(category_id: int, body: CategoryUpdate, db: Session = Depends(get_db)):
    category = svc.update_category(db, category_id, **body.model_dump(exclude_none=True))
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    return category


@router.delete("/categories/{category_id}", status_code=204)
def delete_category(category_id: int, db: Session = Depends(get_db)):
    if not svc.delete_category(db, category_id):
        raise HTTPException(status_code=404, detail="Category not found")


# ---------------------------------------------------------------------------
# Product endpoints
# ---------------------------------------------------------------------------

@router.get("/products", response_model=List[ProductOut])
def list_products(skip: int = 0, limit: int = 20, db: Session = Depends(get_db)):
    products = svc.get_products(db, skip=skip, limit=limit)
    return [_serialize_product(p) for p in products]


@router.post("/products", response_model=ProductOut, status_code=201)
def create_product(body: ProductCreate, db: Session = Depends(get_db)):
    product = svc.create_product(db, **body.model_dump())
    return _serialize_product(product)


@router.get("/products/{product_id}", response_model=ProductWithInventoryOut)
def get_product(product_id: int, db: Session = Depends(get_db)):
    product = svc.get_product(db, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    data = _serialize_product(product)
    if product.inventory:
        data["inventory"] = _serialize_inventory(product.inventory)
    return data


@router.put("/products/{product_id}", response_model=ProductOut)
def update_product(product_id: int, body: ProductUpdate, db: Session = Depends(get_db)):
    product = svc.update_product(db, product_id, **body.model_dump(exclude_none=True))
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return _serialize_product(product)


@router.delete("/products/{product_id}", status_code=204)
def delete_product(product_id: int, db: Session = Depends(get_db)):
    if not svc.delete_product(db, product_id):
        raise HTTPException(status_code=404, detail="Product not found")


# ---------------------------------------------------------------------------
# Inventory endpoints
# ---------------------------------------------------------------------------

@router.get("/products/{product_id}/inventory", response_model=InventoryOut)
def get_inventory(product_id: int, db: Session = Depends(get_db)):
    inv = svc.get_inventory(db, product_id)
    if not inv:
        raise HTTPException(status_code=404, detail="Inventory not found")
    return _serialize_inventory(inv)


@router.put("/products/{product_id}/inventory", response_model=InventoryOut)
def update_inventory(product_id: int, body: InventoryUpdate, db: Session = Depends(get_db)):
    inv = svc.update_inventory(db, product_id, **body.model_dump(exclude_none=True))
    if not inv:
        raise HTTPException(status_code=404, detail="Inventory not found")
    return _serialize_inventory(inv)


@router.post("/products/{product_id}/inventory/adjust", response_model=InventoryOut)
def adjust_inventory(product_id: int, body: InventoryAdjust, db: Session = Depends(get_db)):
    inv = svc.adjust_inventory(db, product_id, body.delta)
    if not inv:
        raise HTTPException(status_code=404, detail="Inventory not found")
    return _serialize_inventory(inv)


# ---------------------------------------------------------------------------
# Search endpoint
# ---------------------------------------------------------------------------

@router.get("/search", response_model=List[ProductOut])
def search_products(
    q: Optional[str] = None,
    category_id: Optional[int] = None,
    brand: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    in_stock: Optional[bool] = None,
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
):
    products = svc.search_products(
        db,
        q=q,
        category_id=category_id,
        brand=brand,
        min_price=min_price,
        max_price=max_price,
        in_stock=in_stock,
        skip=skip,
        limit=limit,
    )
    return [_serialize_product(p) for p in products]
