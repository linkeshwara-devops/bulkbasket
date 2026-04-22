"""BulkBasket - Analytics Routes"""
from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt
from app import db
from app.models import Order, OrderItem, Product, OrderStatus

analytics_bp = Blueprint("analytics", __name__)


@analytics_bp.route("/sales", methods=["GET"])
@jwt_required()
def sales_analytics():
    claims = get_jwt()
    if claims.get("role") not in ("admin", "supplier"):
        return jsonify({"error": "Forbidden"}), 403

    # Revenue by month (last 6 months)
    monthly = db.session.execute(db.text("""
        SELECT strftime('%Y-%m', created_at) as month,
               COUNT(*) as order_count,
               SUM(grand_total) as revenue
        FROM orders
        WHERE status != 'cancelled'
          AND created_at >= date('now', '-6 months')
        GROUP BY month
        ORDER BY month
    """)).fetchall()

    # Top products by revenue
    top_products = db.session.execute(db.text("""
        SELECT p.name, SUM(oi.line_total) as revenue, SUM(oi.quantity) as units_sold
        FROM order_items oi
        JOIN products p ON p.id = oi.product_id
        JOIN orders o ON o.id = oi.order_id
        WHERE o.status != 'cancelled'
        GROUP BY p.id, p.name
        ORDER BY revenue DESC
        LIMIT 10
    """)).fetchall()

    return jsonify({
        "monthly_revenue": [
            {"month": r[0], "order_count": r[1], "revenue": float(r[2] or 0)}
            for r in monthly
        ],
        "top_products": [
            {"name": r[0], "revenue": float(r[1] or 0), "units_sold": int(r[2] or 0)}
            for r in top_products
        ],
    })
