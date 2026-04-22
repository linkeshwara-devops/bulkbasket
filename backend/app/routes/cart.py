"""BulkBasket - Cart Routes"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models import CartItem, Product

cart_bp = Blueprint("cart", __name__)


@cart_bp.route("/", methods=["GET"])
@jwt_required()
def get_cart():
    user_id = int(get_jwt_identity())
    items = CartItem.query.filter_by(user_id=user_id).all()
    data = [i.to_dict() for i in items]
    grand_total = round(sum(i["subtotal"] for i in data), 2)
    return jsonify({"items": data, "item_count": len(data), "grand_total": grand_total})


@cart_bp.route("/", methods=["POST"])
@jwt_required()
def add_to_cart():
    user_id = int(get_jwt_identity())
    data = request.get_json()
    product_id = data.get("product_id")
    qty = data.get("quantity", 1)

    if qty < 1:
        return jsonify({"error": "Quantity must be at least 1"}), 400

    product = Product.query.filter_by(id=product_id, is_active=True).first_or_404()
    if qty < product.min_order_qty:
        return jsonify({"error": f"Minimum order quantity is {product.min_order_qty}"}), 400

    existing = CartItem.query.filter_by(user_id=user_id, product_id=product_id).first()
    if existing:
        existing.quantity = qty
    else:
        db.session.add(CartItem(user_id=user_id, product_id=product_id, quantity=qty))

    db.session.commit()
    return jsonify({"message": "Cart updated"})


@cart_bp.route("/<int:item_id>", methods=["DELETE"])
@jwt_required()
def remove_from_cart(item_id):
    user_id = int(get_jwt_identity())
    item = CartItem.query.filter_by(id=item_id, user_id=user_id).first_or_404()
    db.session.delete(item)
    db.session.commit()
    return jsonify({"message": "Item removed"})


@cart_bp.route("/clear", methods=["DELETE"])
@jwt_required()
def clear_cart():
    user_id = int(get_jwt_identity())
    CartItem.query.filter_by(user_id=user_id).delete()
    db.session.commit()
    return jsonify({"message": "Cart cleared"})
