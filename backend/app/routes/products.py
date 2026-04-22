"""
BulkBasket - Products Routes
Browse catalog, search, filter, and get pricing tiers.
"""

from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt
from sqlalchemy import or_, and_
from app import db
from app.models import Product, Category, Inventory, PricingTier

products_bp = Blueprint("products", __name__)


@products_bp.route("/", methods=["GET"])
def list_products():
    """List products with search, filter, and pagination."""
    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 20, type=int), 100)
    search = request.args.get("search", "").strip()
    category_slug = request.args.get("category")
    min_price = request.args.get("min_price", type=float)
    max_price = request.args.get("max_price", type=float)
    in_stock_only = request.args.get("in_stock", "false").lower() == "true"
    sort = request.args.get("sort", "name")  # name, price_asc, price_desc, newest

    query = Product.query.filter_by(is_active=True).join(Product.inventory, isouter=True)

    if search:
        query = query.filter(or_(
            Product.name.ilike(f"%{search}%"),
            Product.tags.ilike(f"%{search}%"),
            Product.description.ilike(f"%{search}%"),
        ))

    if category_slug:
        cat = Category.query.filter_by(slug=category_slug).first()
        if cat:
            # Include subcategories
            cat_ids = [cat.id] + [s.id for s in cat.subcategories]
            query = query.filter(Product.category_id.in_(cat_ids))

    if min_price is not None:
        query = query.filter(Product.base_price >= min_price)
    if max_price is not None:
        query = query.filter(Product.base_price <= max_price)
    if in_stock_only:
        query = query.filter(Inventory.total_stock > Inventory.reserved_stock)

    sort_map = {
        "name": Product.name.asc(),
        "price_asc": Product.base_price.asc(),
        "price_desc": Product.base_price.desc(),
        "newest": Product.created_at.desc(),
    }
    query = query.order_by(sort_map.get(sort, Product.name.asc()))

    paginated = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        "products": [p.to_dict() for p in paginated.items],
        "total": paginated.total,
        "pages": paginated.pages,
        "current_page": page,
        "per_page": per_page,
    })


@products_bp.route("/<int:product_id>", methods=["GET"])
def get_product(product_id):
    """Get a single product with pricing tiers."""
    product = Product.query.filter_by(id=product_id, is_active=True).first_or_404()
    return jsonify(product.to_dict(include_tiers=True))


@products_bp.route("/slug/<slug>", methods=["GET"])
def get_product_by_slug(slug):
    """Get product by slug."""
    product = Product.query.filter_by(slug=slug, is_active=True).first_or_404()
    return jsonify(product.to_dict(include_tiers=True))


@products_bp.route("/price-check", methods=["GET"])
def price_check():
    """Return applicable price for a given product + quantity."""
    product_id = request.args.get("product_id", type=int)
    qty = request.args.get("qty", type=int)
    if not product_id or not qty:
        return jsonify({"error": "product_id and qty required"}), 400

    product = Product.query.filter_by(id=product_id, is_active=True).first_or_404()
    price = float(product.get_price_for_qty(qty))
    return jsonify({
        "product_id": product_id,
        "quantity": qty,
        "unit_price": price,
        "subtotal": round(price * qty, 2),
        "tiers": [t.to_dict() for t in product.pricing_tiers],
    })


# ─── Categories ───


@products_bp.route("/categories", methods=["GET"])
def list_categories():
    """List top-level categories with subcategories."""
    cats = Category.query.filter_by(parent_id=None, is_active=True)\
                         .order_by(Category.sort_order).all()
    return jsonify([{**c.to_dict(),
                     "subcategories": [s.to_dict() for s in c.subcategories if s.is_active]}
                    for c in cats])


# ─── Admin product management ───


@products_bp.route("/", methods=["POST"])
@jwt_required()
def create_product():
    """Admin: create a new product."""
    claims = get_jwt()
    if claims.get("role") not in ("admin", "supplier"):
        return jsonify({"error": "Forbidden"}), 403

    data = request.get_json()
    required = ["name", "category_id", "base_price", "unit"]
    for f in required:
        if not data.get(f):
            return jsonify({"error": f"'{f}' is required"}), 400

    slug = data["name"].lower().replace(" ", "-").replace("/", "-")
    # Ensure slug uniqueness
    if Product.query.filter_by(slug=slug).first():
        slug = f"{slug}-{Product.query.count()}"

    product = Product(
        name=data["name"],
        slug=slug,
        category_id=data["category_id"],
        description=data.get("description"),
        sku=data.get("sku"),
        image_url=data.get("image_url"),
        unit=data["unit"],
        min_order_qty=data.get("min_order_qty", 1),
        base_price=data["base_price"],
        tax_rate=data.get("tax_rate", 0),
        tags=data.get("tags", ""),
    )
    db.session.add(product)
    db.session.flush()

    # Default inventory record
    inv = Inventory(product_id=product.id, total_stock=data.get("initial_stock", 0))
    db.session.add(inv)

    # Pricing tiers
    for tier in data.get("pricing_tiers", []):
        pt = PricingTier(product_id=product.id, **tier)
        db.session.add(pt)

    db.session.commit()
    return jsonify(product.to_dict(include_tiers=True)), 201


@products_bp.route("/<int:product_id>", methods=["PUT"])
@jwt_required()
def update_product(product_id):
    """Admin: update product details."""
    claims = get_jwt()
    if claims.get("role") not in ("admin", "supplier"):
        return jsonify({"error": "Forbidden"}), 403

    product = Product.query.get_or_404(product_id)
    data = request.get_json()

    fields = ["name", "description", "image_url", "unit", "min_order_qty",
              "base_price", "tax_rate", "tags", "is_active", "category_id"]
    for f in fields:
        if f in data:
            setattr(product, f, data[f])

    # Update inventory if provided
    if "stock" in data and product.inventory:
        product.inventory.total_stock = data["stock"]
        product.inventory.reorder_level = data.get("reorder_level", product.inventory.reorder_level)

    db.session.commit()
    return jsonify(product.to_dict(include_tiers=True))
