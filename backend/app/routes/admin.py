"""BulkBasket - Admin Routes"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt
from app import db
from app.models import User, Business, Order, Product, Inventory, OrderStatus

admin_bp = Blueprint("admin", __name__)


def _require_admin():
    claims = get_jwt()
    if claims.get("role") != "admin":
        return jsonify({"error": "Admin access required"}), 403
    return None


@admin_bp.route("/dashboard", methods=["GET"])
@jwt_required()
def dashboard_stats():
    err = _require_admin()
    if err:
        return err
    total_orders = Order.query.count()
    pending_orders = Order.query.filter_by(status=OrderStatus.PENDING).count()
    total_users = User.query.count()
    total_products = Product.query.filter_by(is_active=True).count()
    revenue_result = db.session.execute(
        db.text("SELECT COALESCE(SUM(grand_total), 0) FROM orders WHERE status != 'cancelled'")
    ).scalar()
    low_stock = Inventory.query.filter(
        Inventory.total_stock <= Inventory.reorder_level
    ).count()
    return jsonify({
        "total_orders": total_orders,
        "pending_orders": pending_orders,
        "total_users": total_users,
        "total_products": total_products,
        "total_revenue": float(revenue_result or 0),
        "low_stock_alerts": low_stock,
    })


@admin_bp.route("/orders", methods=["GET"])
@jwt_required()
def list_all_orders():
    err = _require_admin()
    if err:
        return err
    page = request.args.get("page", 1, type=int)
    status = request.args.get("status")
    q = Order.query
    if status:
        q = q.filter_by(status=OrderStatus(status))
    q = q.order_by(Order.created_at.desc())
    p = q.paginate(page=page, per_page=20, error_out=False)
    return jsonify({
        "orders": [o.to_dict() for o in p.items],
        "total": p.total, "pages": p.pages,
    })


@admin_bp.route("/users", methods=["GET"])
@jwt_required()
def list_users():
    err = _require_admin()
    if err:
        return err
    users = User.query.order_by(User.created_at.desc()).all()
    return jsonify({"users": [u.to_dict() for u in users]})


@admin_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@jwt_required()
def toggle_user(user_id):
    err = _require_admin()
    if err:
        return err
    user = User.query.get_or_404(user_id)
    user.is_active = not user.is_active
    db.session.commit()
    return jsonify({"is_active": user.is_active})


@admin_bp.route("/inventory", methods=["GET"])
@jwt_required()
def list_inventory():
    err = _require_admin()
    if err:
        return err
    items = Inventory.query.all()
    return jsonify([{
        "product_id": i.product_id,
        "product_name": i.product.name,
        "total_stock": i.total_stock,
        "reserved_stock": i.reserved_stock,
        "available_stock": i.available_stock,
        "reorder_level": i.reorder_level,
        "low_stock": i.available_stock <= i.reorder_level,
    } for i in items])


@admin_bp.route("/inventory/<int:product_id>", methods=["PUT"])
@jwt_required()
def update_inventory(product_id):
    err = _require_admin()
    if err:
        return err
    inv = Inventory.query.filter_by(product_id=product_id).first_or_404()
    data = request.get_json()
    if "total_stock" in data:
        inv.total_stock = data["total_stock"]
    if "reorder_level" in data:
        inv.reorder_level = data["reorder_level"]
    db.session.commit()
    return jsonify({"message": "Inventory updated"})
