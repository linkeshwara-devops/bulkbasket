"""BulkBasket - Invoices Routes"""
from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from app.models import Invoice, Order

invoices_bp = Blueprint("invoices", __name__)


@invoices_bp.route("/", methods=["GET"])
@jwt_required()
def list_invoices():
    user_id = int(get_jwt_identity())
    claims = get_jwt()
    if claims.get("role") == "admin":
        invoices = Invoice.query.all()
    else:
        invoices = Invoice.query.join(Order).filter(Order.buyer_id == user_id).all()
    return jsonify([i.to_dict() for i in invoices])


@invoices_bp.route("/<int:invoice_id>", methods=["GET"])
@jwt_required()
def get_invoice(invoice_id):
    user_id = int(get_jwt_identity())
    invoice = Invoice.query.get_or_404(invoice_id)
    claims = get_jwt()
    if claims.get("role") != "admin" and invoice.order.buyer_id != user_id:
        return jsonify({"error": "Forbidden"}), 403
    return jsonify({**invoice.to_dict(), "order": invoice.order.to_dict(include_items=True)})
