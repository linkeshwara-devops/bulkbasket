"""
BulkBasket - Database Models
Normalized schema supporting SQLite (dev) and PostgreSQL (prod).
"""

from datetime import datetime
from decimal import Decimal
import enum
from app import db


# ─────────────────────────── Enums ───────────────────────────


class UserRole(str, enum.Enum):
    BUYER = "buyer"
    SUPPLIER = "supplier"
    ADMIN = "admin"


class OrderStatus(str, enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class PaymentStatus(str, enum.Enum):
    UNPAID = "unpaid"
    PAID = "paid"
    REFUNDED = "refunded"


class RecurrenceFrequency(str, enum.Enum):
    WEEKLY = "weekly"
    BIWEEKLY = "biweekly"
    MONTHLY = "monthly"


# ─────────────────────────── Models ───────────────────────────


class TimestampMixin:
    """Adds created_at/updated_at to any model."""
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow,
                           onupdate=datetime.utcnow, nullable=False)


class User(TimestampMixin, db.Model):
    """Platform user - buyer, supplier, or admin."""
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20))
    role = db.Column(db.Enum(UserRole), default=UserRole.BUYER, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    last_login = db.Column(db.DateTime)

    # Relationships
    business = db.relationship("Business", back_populates="owner", uselist=False)
    cart_items = db.relationship("CartItem", back_populates="user", cascade="all, delete-orphan")
    orders = db.relationship("Order", back_populates="buyer", foreign_keys="Order.buyer_id")

    def to_dict(self):
        return {
            "id": self.id,
            "email": self.email,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "phone": self.phone,
            "role": self.role.value,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat(),
        }


class Business(TimestampMixin, db.Model):
    """Business profile linked to a buyer user."""
    __tablename__ = "businesses"

    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True)
    name = db.Column(db.String(255), nullable=False)
    registration_number = db.Column(db.String(100), unique=True)
    business_type = db.Column(db.String(100))  # e.g. Restaurant, Retailer, Hotel
    address_line1 = db.Column(db.String(255))
    address_line2 = db.Column(db.String(255))
    city = db.Column(db.String(100))
    state = db.Column(db.String(100))
    pincode = db.Column(db.String(20))
    gst_number = db.Column(db.String(50))
    credit_limit = db.Column(db.Numeric(12, 2), default=0)
    is_verified = db.Column(db.Boolean, default=False)

    owner = db.relationship("User", back_populates="business")
    orders = db.relationship("Order", back_populates="business")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "registration_number": self.registration_number,
            "business_type": self.business_type,
            "city": self.city,
            "state": self.state,
            "gst_number": self.gst_number,
            "credit_limit": float(self.credit_limit or 0),
            "is_verified": self.is_verified,
        }


class Category(TimestampMixin, db.Model):
    """Product categories (supports nesting via parent_id)."""
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    slug = db.Column(db.String(120), unique=True, nullable=False)
    description = db.Column(db.Text)
    image_url = db.Column(db.String(500))
    parent_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    sort_order = db.Column(db.Integer, default=0)

    parent = db.relationship("Category", remote_side=[id], backref="subcategories")
    products = db.relationship("Product", back_populates="category")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "description": self.description,
            "image_url": self.image_url,
            "parent_id": self.parent_id,
        }


class Product(TimestampMixin, db.Model):
    """Grocery product in the catalog."""
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False)
    name = db.Column(db.String(255), nullable=False)
    slug = db.Column(db.String(280), unique=True, nullable=False)
    description = db.Column(db.Text)
    sku = db.Column(db.String(100), unique=True)
    image_url = db.Column(db.String(500))
    unit = db.Column(db.String(50))        # e.g. kg, litre, piece, carton
    min_order_qty = db.Column(db.Integer, default=1)
    base_price = db.Column(db.Numeric(10, 2), nullable=False)
    tax_rate = db.Column(db.Numeric(5, 2), default=0)  # percentage
    is_active = db.Column(db.Boolean, default=True)
    tags = db.Column(db.String(500))       # comma-separated

    category = db.relationship("Category", back_populates="products")
    inventory = db.relationship("Inventory", back_populates="product", uselist=False,
                                cascade="all, delete-orphan")
    pricing_tiers = db.relationship("PricingTier", back_populates="product",
                                    cascade="all, delete-orphan", order_by="PricingTier.min_qty")

    def get_price_for_qty(self, qty: int) -> Decimal:
        """Return the applicable tiered price for the given quantity."""
        applicable = [t for t in self.pricing_tiers if qty >= t.min_qty]
        if applicable:
            return applicable[-1].price_per_unit
        return self.base_price

    def to_dict(self, include_tiers: bool = False):
        data = {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "description": self.description,
            "sku": self.sku,
            "image_url": self.image_url,
            "unit": self.unit,
            "min_order_qty": self.min_order_qty,
            "base_price": float(self.base_price),
            "tax_rate": float(self.tax_rate),
            "category": self.category.to_dict() if self.category else None,
            "stock": self.inventory.available_stock if self.inventory else 0,
            "tags": self.tags.split(",") if self.tags else [],
        }
        if include_tiers:
            data["pricing_tiers"] = [t.to_dict() for t in self.pricing_tiers]
        return data


class Inventory(TimestampMixin, db.Model):
    """Stock levels per product."""
    __tablename__ = "inventory"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), unique=True, nullable=False)
    total_stock = db.Column(db.Integer, default=0, nullable=False)
    reserved_stock = db.Column(db.Integer, default=0, nullable=False)  # in pending orders
    reorder_level = db.Column(db.Integer, default=10)
    warehouse_location = db.Column(db.String(100))

    product = db.relationship("Product", back_populates="inventory")

    @property
    def available_stock(self) -> int:
        return max(0, self.total_stock - self.reserved_stock)


class PricingTier(TimestampMixin, db.Model):
    """Volume discount tiers per product."""
    __tablename__ = "pricing_tiers"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    min_qty = db.Column(db.Integer, nullable=False)   # minimum qty to activate this tier
    price_per_unit = db.Column(db.Numeric(10, 2), nullable=False)
    label = db.Column(db.String(100))                 # e.g. "Bulk (50+)", "Wholesale (100+)"

    product = db.relationship("Product", back_populates="pricing_tiers")

    def to_dict(self):
        return {
            "id": self.id,
            "min_qty": self.min_qty,
            "price_per_unit": float(self.price_per_unit),
            "label": self.label,
        }


class CartItem(TimestampMixin, db.Model):
    """Persistent shopping cart items per user."""
    __tablename__ = "cart_items"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)

    user = db.relationship("User", back_populates="cart_items")
    product = db.relationship("Product")

    __table_args__ = (db.UniqueConstraint("user_id", "product_id", name="uq_cart_user_product"),)

    def to_dict(self):
        price = float(self.product.get_price_for_qty(self.quantity))
        return {
            "id": self.id,
            "product": self.product.to_dict(),
            "quantity": self.quantity,
            "unit_price": price,
            "subtotal": round(price * self.quantity, 2),
        }


class DeliverySlot(TimestampMixin, db.Model):
    """Available delivery time slots."""
    __tablename__ = "delivery_slots"

    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False)
    time_label = db.Column(db.String(50), nullable=False)  # e.g. "9AM - 1PM"
    max_orders = db.Column(db.Integer, default=20)
    booked_count = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)

    orders = db.relationship("Order", back_populates="delivery_slot")

    @property
    def is_available(self) -> bool:
        return self.is_active and self.booked_count < self.max_orders

    def to_dict(self):
        return {
            "id": self.id,
            "date": self.date.isoformat(),
            "time_label": self.time_label,
            "available": self.is_available,
            "slots_remaining": max(0, self.max_orders - self.booked_count),
        }


class Order(TimestampMixin, db.Model):
    """A bulk grocery order placed by a business."""
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    order_number = db.Column(db.String(50), unique=True, nullable=False)
    buyer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    business_id = db.Column(db.Integer, db.ForeignKey("businesses.id"), nullable=False)
    delivery_slot_id = db.Column(db.Integer, db.ForeignKey("delivery_slots.id"))

    status = db.Column(db.Enum(OrderStatus), default=OrderStatus.PENDING)
    payment_status = db.Column(db.Enum(PaymentStatus), default=PaymentStatus.UNPAID)

    subtotal = db.Column(db.Numeric(12, 2), nullable=False)
    tax_total = db.Column(db.Numeric(12, 2), default=0)
    discount_total = db.Column(db.Numeric(12, 2), default=0)
    delivery_charge = db.Column(db.Numeric(10, 2), default=0)
    grand_total = db.Column(db.Numeric(12, 2), nullable=False)

    delivery_address = db.Column(db.Text)
    notes = db.Column(db.Text)

    # Recurring orders
    is_recurring = db.Column(db.Boolean, default=False)
    recurrence_frequency = db.Column(db.Enum(RecurrenceFrequency), nullable=True)
    next_recurrence_date = db.Column(db.Date, nullable=True)

    buyer = db.relationship("User", back_populates="orders", foreign_keys=[buyer_id])
    business = db.relationship("Business", back_populates="orders")
    delivery_slot = db.relationship("DeliverySlot", back_populates="orders")
    items = db.relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    invoice = db.relationship("Invoice", back_populates="order", uselist=False)

    def to_dict(self, include_items: bool = False):
        data = {
            "id": self.id,
            "order_number": self.order_number,
            "status": self.status.value,
            "payment_status": self.payment_status.value,
            "subtotal": float(self.subtotal),
            "tax_total": float(self.tax_total),
            "discount_total": float(self.discount_total),
            "delivery_charge": float(self.delivery_charge),
            "grand_total": float(self.grand_total),
            "delivery_address": self.delivery_address,
            "notes": self.notes,
            "is_recurring": self.is_recurring,
            "recurrence_frequency": self.recurrence_frequency.value if self.recurrence_frequency else None,
            "created_at": self.created_at.isoformat(),
            "delivery_slot": self.delivery_slot.to_dict() if self.delivery_slot else None,
        }
        if include_items:
            data["items"] = [i.to_dict() for i in self.items]
        return data


class OrderItem(db.Model):
    """Individual line items within an order."""
    __tablename__ = "order_items"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)   # locked at order time
    tax_rate = db.Column(db.Numeric(5, 2), default=0)
    line_total = db.Column(db.Numeric(12, 2), nullable=False)

    order = db.relationship("Order", back_populates="items")
    product = db.relationship("Product")

    def to_dict(self):
        return {
            "id": self.id,
            "product": self.product.to_dict() if self.product else None,
            "quantity": self.quantity,
            "unit_price": float(self.unit_price),
            "tax_rate": float(self.tax_rate),
            "line_total": float(self.line_total),
        }


class Invoice(TimestampMixin, db.Model):
    """Invoice generated for a completed order."""
    __tablename__ = "invoices"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False, unique=True)
    invoice_number = db.Column(db.String(50), unique=True, nullable=False)
    issued_date = db.Column(db.Date, nullable=False)
    due_date = db.Column(db.Date, nullable=False)
    amount_due = db.Column(db.Numeric(12, 2), nullable=False)
    amount_paid = db.Column(db.Numeric(12, 2), default=0)
    pdf_path = db.Column(db.String(500))   # path to generated PDF

    order = db.relationship("Order", back_populates="invoice")

    def to_dict(self):
        return {
            "id": self.id,
            "invoice_number": self.invoice_number,
            "order_id": self.order_id,
            "issued_date": self.issued_date.isoformat(),
            "due_date": self.due_date.isoformat(),
            "amount_due": float(self.amount_due),
            "amount_paid": float(self.amount_paid),
            "balance": float(self.amount_due - self.amount_paid),
            "pdf_path": self.pdf_path,
        }
