"""
BulkBasket - Orders Routes
Place orders, view history, manage recurring orders.
"""

import uuid
from datetime import date, timedelta
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from app import db
from app.models import (Order, OrderItem, CartItem, Product, Business,
                        DeliverySlot, Invoice, OrderStatus, PaymentStatus,
                        RecurrenceFrequency, Inventory)

orders_bp = Blueprint("orders", __name__)


def _generate_order_number() -> str:
    return f"BB-{date.today().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"


def _generate_invoice_number() -> str:
    return f"INV-{date.today().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"


@orders_bp.route("/", methods=["POST"])
@jwt_required()
def place_order():
    """Place a new bulk order from current cart."""
    user_id = int(get_jwt_identity())
    data = request.get_json()

    business = Business.query.filter_by(owner_id=user_id).first()
    if not business:
        return jsonify({"error": "No business profile found"}), 400

    cart_items = CartItem.query.filter_by(user_id=user_id).all()
    if not cart_items:
        return jsonify({"error": "Cart is empty"}), 400

    # Validate delivery slot
    slot = None
    if data.get("delivery_slot_id"):
        slot = DeliverySlot.query.get(data["delivery_slot_id"])
        if not slot or not slot.is_available:
            return jsonify({"error": "Selected delivery slot is unavailable"}), 400

    # Build order items + calculate totals
    subtotal = 0.0
    tax_total = 0.0
    order_items = []

    for ci in cart_items:
        product = ci.product
        if not product or not product.is_active:
            return jsonify({"error": f"Product '{product.name}' is no longer available"}), 400
        if product.inventory and ci.quantity > product.inventory.available_stock:
            return jsonify({"error": f"Insufficient stock for '{product.name}'"}), 400

        unit_price = float(product.get_price_for_qty(ci.quantity))
        line_total = round(unit_price * ci.quantity, 2)
        tax_amount = round(line_total * float(product.tax_rate) / 100, 2)

        subtotal += line_total
        tax_total += tax_amount
        order_items.append(OrderItem(
            product_id=product.id,
            quantity=ci.quantity,
            unit_price=unit_price,
            tax_rate=product.tax_rate,
            line_total=line_total,
        ))

    delivery_charge = 0.0 if subtotal >= 5000 else 200.0  # free above ₹5000
    grand_total = round(subtotal + tax_total + delivery_charge, 2)

    order = Order(
        order_number=_generate_order_number(),
        buyer_id=user_id,
        business_id=business.id,
        delivery_slot_id=slot.id if slot else None,
        subtotal=subtotal,
        tax_total=tax_total,
        delivery_charge=delivery_charge,
        grand_total=grand_total,
        delivery_address=data.get("delivery_address", ""),
        notes=data.get("notes"),
        is_recurring=data.get("is_recurring", False),
        recurrence_frequency=RecurrenceFrequency(data["recurrence_frequency"])
            if data.get("recurrence_frequency") else None,
    )
    db.session.add(order)
    db.session.flush()

    for oi in order_items:
        oi.order_id = order.id
        db.session.add(oi)
        # Reserve stock
        if oi.product_id:
            inv = Inventory.query.filter_by(product_id=oi.product_id).first()
            if inv:
                inv.reserved_stock += oi.quantity

    if slot:
        slot.booked_count += 1

    # Auto-generate invoice
    issued = date.today()
    invoice = Invoice(
        order_id=order.id,
        invoice_number=_generate_invoice_number(),
        issued_date=issued,
        due_date=issued + timedelta(days=30),
        amount_due=grand_total,
    )
    db.session.add(invoice)

    # Calculate next recurrence date
    if order.is_recurring and order.recurrence_frequency:
        freq_days = {"weekly": 7, "biweekly": 14, "monthly": 30}
        days = freq_days.get(order.recurrence_frequency.value, 7)
        order.next_recurrence_date = date.today() + timedelta(days=days)

    # Clear cart
    CartItem.query.filter_by(user_id=user_id).delete()
    db.session.commit()

    return jsonify(order.to_dict(include_items=True)), 201


@orders_bp.route("/", methods=["GET"])
@jwt_required()
def list_orders():
    """List orders for the current buyer."""
    user_id = int(get_jwt_identity())
    page = request.args.get("page", 1, type=int)
    status = request.args.get("status")

    query = Order.query.filter_by(buyer_id=user_id)
    if status:
        query = query.filter_by(status=OrderStatus(status))
    query = query.order_by(Order.created_at.desc())

    paginated = query.paginate(page=page, per_page=20, error_out=False)
    return jsonify({
        "orders": [o.to_dict() for o in paginated.items],
        "total": paginated.total,
        "pages": paginated.pages,
    })


@orders_bp.route("/<int:order_id>", methods=["GET"])
@jwt_required()
def get_order(order_id):
    """Get order details with all line items."""
    user_id = int(get_jwt_identity())
    claims = get_jwt()
    order = Order.query.get_or_404(order_id)

    # Buyers can only see their own orders; admins see all
    if claims.get("role") not in ("admin", "supplier") and order.buyer_id != user_id:
        return jsonify({"error": "Forbidden"}), 403

    return jsonify(order.to_dict(include_items=True))


@orders_bp.route("/<int:order_id>/cancel", methods=["POST"])
@jwt_required()
def cancel_order(order_id):
    """Cancel a pending order."""
    user_id = int(get_jwt_identity())
    order = Order.query.get_or_404(order_id)

    if order.buyer_id != user_id:
        return jsonify({"error": "Forbidden"}), 403
    if order.status not in (OrderStatus.PENDING, OrderStatus.CONFIRMED):
        return jsonify({"error": "Order cannot be cancelled at this stage"}), 400

    order.status = OrderStatus.CANCELLED

    # Release reserved stock
    for item in order.items:
        inv = Inventory.query.filter_by(product_id=item.product_id).first()
        if inv:
            inv.reserved_stock = max(0, inv.reserved_stock - item.quantity)

    if order.delivery_slot:
        order.delivery_slot.booked_count = max(0, order.delivery_slot.booked_count - 1)

    db.session.commit()
    return jsonify({"message": "Order cancelled", "order": order.to_dict()})


@orders_bp.route("/<int:order_id>/status", methods=["PUT"])
@jwt_required()
def update_order_status(order_id):
    """Admin: update order status."""
    claims = get_jwt()
    if claims.get("role") not in ("admin", "supplier"):
        return jsonify({"error": "Forbidden"}), 403

    order = Order.query.get_or_404(order_id)
    data = request.get_json()
    try:
        order.status = OrderStatus(data["status"])
        if data.get("payment_status"):
            order.payment_status = PaymentStatus(data["payment_status"])
        db.session.commit()
    except ValueError:
        return jsonify({"error": "Invalid status value"}), 400

    return jsonify(order.to_dict())
