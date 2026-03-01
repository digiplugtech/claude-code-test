import json
from datetime import datetime
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.catalog import Category, Inventory, Product


# ---------------------------------------------------------------------------
# Category helpers
# ---------------------------------------------------------------------------

def get_categories(db: Session, parent_id: Optional[int] = None) -> List[Category]:
    query = db.query(Category).filter(Category.is_active == True)
    if parent_id is not None:
        query = query.filter(Category.parent_id == parent_id)
    else:
        query = query.filter(Category.parent_id == None)
    return query.all()


def get_category(db: Session, category_id: int) -> Optional[Category]:
    return db.query(Category).filter(
        Category.id == category_id, Category.is_active == True
    ).first()


def create_category(db: Session, name: str, slug: str, image_url: Optional[str] = None, parent_id: Optional[int] = None) -> Category:
    category = Category(name=name, slug=slug, image_url=image_url, parent_id=parent_id)
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


def update_category(db: Session, category_id: int, **kwargs) -> Optional[Category]:
    category = get_category(db, category_id)
    if not category:
        return None
    for key, value in kwargs.items():
        if value is not None:
            setattr(category, key, value)
    db.commit()
    db.refresh(category)
    return category


def delete_category(db: Session, category_id: int) -> bool:
    category = get_category(db, category_id)
    if not category:
        return False
    category.is_active = False
    db.commit()
    return True


# ---------------------------------------------------------------------------
# Product helpers
# ---------------------------------------------------------------------------

def _deserialize_images(product: Product) -> List[str]:
    if product.images_json:
        try:
            return json.loads(product.images_json)
        except (json.JSONDecodeError, TypeError):
            return []
    return []


def get_products(db: Session, skip: int = 0, limit: int = 20) -> List[Product]:
    return db.query(Product).filter(Product.is_active == True).offset(skip).limit(limit).all()


def get_product(db: Session, product_id: int) -> Optional[Product]:
    return db.query(Product).filter(
        Product.id == product_id, Product.is_active == True
    ).first()


def create_product(
    db: Session,
    name: str,
    sku: str,
    category_id: int,
    price: float,
    mrp: float,
    description: Optional[str] = None,
    brand: Optional[str] = None,
    unit: Optional[str] = None,
    weight_grams: Optional[int] = None,
    images: Optional[List[str]] = None,
) -> Product:
    images_json = json.dumps(images) if images else None
    product = Product(
        name=name,
        sku=sku,
        description=description,
        category_id=category_id,
        price=price,
        mrp=mrp,
        brand=brand,
        unit=unit,
        weight_grams=weight_grams,
        images_json=images_json,
    )
    db.add(product)
    db.flush()  # get auto-generated product.id before creating Inventory

    inventory = Inventory(product_id=product.id)
    db.add(inventory)
    db.commit()
    db.refresh(product)
    return product


def update_product(db: Session, product_id: int, **kwargs) -> Optional[Product]:
    product = get_product(db, product_id)
    if not product:
        return None
    if "images" in kwargs:
        kwargs["images_json"] = json.dumps(kwargs.pop("images")) if kwargs["images"] is not None else None
    kwargs["updated_at"] = datetime.utcnow()
    for key, value in kwargs.items():
        if value is not None:
            setattr(product, key, value)
    db.commit()
    db.refresh(product)
    return product


def delete_product(db: Session, product_id: int) -> bool:
    product = get_product(db, product_id)
    if not product:
        return False
    product.is_active = False
    db.commit()
    return True


# ---------------------------------------------------------------------------
# Inventory helpers
# ---------------------------------------------------------------------------

def get_inventory(db: Session, product_id: int) -> Optional[Inventory]:
    return db.query(Inventory).filter(Inventory.product_id == product_id).first()


def update_inventory(
    db: Session,
    product_id: int,
    stock_quantity: Optional[int] = None,
    low_stock_threshold: Optional[int] = None,
    warehouse_location: Optional[str] = None,
) -> Optional[Inventory]:
    inv = get_inventory(db, product_id)
    if not inv:
        return None
    if stock_quantity is not None:
        inv.stock_quantity = stock_quantity
    if low_stock_threshold is not None:
        inv.low_stock_threshold = low_stock_threshold
    if warehouse_location is not None:
        inv.warehouse_location = warehouse_location
    inv.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(inv)
    return inv


def adjust_inventory(db: Session, product_id: int, delta: int) -> Optional[Inventory]:
    inv = get_inventory(db, product_id)
    if not inv:
        return None
    inv.stock_quantity = max(0, inv.stock_quantity + delta)
    inv.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(inv)
    return inv


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------

def _get_descendant_category_ids(db: Session, category_id: int) -> List[int]:
    """Recursively collect category_id and all descendant ids."""
    ids = [category_id]
    children = db.query(Category).filter(
        Category.parent_id == category_id, Category.is_active == True
    ).all()
    for child in children:
        ids.extend(_get_descendant_category_ids(db, child.id))
    return ids


def search_products(
    db: Session,
    q: Optional[str] = None,
    category_id: Optional[int] = None,
    brand: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    in_stock: Optional[bool] = None,
    skip: int = 0,
    limit: int = 20,
) -> List[Product]:
    query = db.query(Product).filter(Product.is_active == True)

    if q:
        query = query.filter(Product.name.ilike(f"%{q}%"))

    if category_id is not None:
        cat_ids = _get_descendant_category_ids(db, category_id)
        query = query.filter(Product.category_id.in_(cat_ids))

    if brand:
        query = query.filter(Product.brand.ilike(f"%{brand}%"))

    if min_price is not None:
        query = query.filter(Product.price >= min_price)

    if max_price is not None:
        query = query.filter(Product.price <= max_price)

    if in_stock is True:
        query = query.join(Inventory).filter(Inventory.stock_quantity > 0)
    elif in_stock is False:
        query = query.join(Inventory).filter(Inventory.stock_quantity == 0)

    return query.offset(skip).limit(limit).all()
