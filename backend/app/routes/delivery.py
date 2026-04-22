"""BulkBasket - Delivery Slots Routes"""
from datetime import date
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt
from app import db
from app.models import DeliverySlot

delivery_bp = Blueprint("delivery", __name__)


@delivery_bp.route("/slots", methods=["GET"])
@jwt_required()
def available_slots():
    """List upcoming available delivery slots."""
    today = date.today()
    slots = DeliverySlot.query.filter(
        DeliverySlot.date >= today,
        DeliverySlot.is_active == True
    ).order_by(DeliverySlot.date, DeliverySlot.time_label).all()
    return jsonify([s.to_dict() for s in slots if s.is_available])


@delivery_bp.route("/slots", methods=["POST"])
@jwt_required()
def create_slot():
    claims = get_jwt()
    if claims.get("role") != "admin":
        return jsonify({"error": "Forbidden"}), 403
    data = request.get_json()
    slot = DeliverySlot(
        date=date.fromisoformat(data["date"]),
        time_label=data["time_label"],
        max_orders=data.get("max_orders", 20),
    )
    db.session.add(slot)
    db.session.commit()
    return jsonify(slot.to_dict()), 201
