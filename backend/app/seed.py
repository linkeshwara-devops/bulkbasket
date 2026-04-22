"""
BulkBasket - Database Seed Script
Populates the database with sample data for development/demo.
Run: flask seed
"""
import click
from flask.cli import with_appcontext
from app import db

@click.command("create-db")
@with_appcontext
def create_db():
    db.create_all()
    click.echo("✅ Database tables created")
import click
from flask.cli import with_appcontext

@click.command("seed")
@with_appcontext
def seed_command():
    seed_database()

def seed_database():
    """Seed all tables with demo data."""
    click.echo("🌱 Seeding BulkBasket database...")

    db.create_all()

    # ── Admin user
    admin = User(
        email="admin@bulkbasket.com",
        password_hash=generate_password_hash("Admin@123"),
        first_name="Super", last_name="Admin",
        role=UserRole.ADMIN, is_active=True,
    )
    db.session.add(admin)

    # ── Buyer user
    buyer = User(
        email="buyer@freshmart.com",
        password_hash=generate_password_hash("Buyer@123"),
        first_name="Ravi", last_name="Kumar",
        phone="9876543210", role=UserRole.BUYER, is_active=True,
    )
    db.session.add(buyer)
    db.session.flush()

    biz = Business(
        owner_id=buyer.id, name="FreshMart Superstore",
        business_type="Retailer", city="Chennai",
        state="Tamil Nadu", pincode="600001",
        gst_number="33AABCU9603R1ZE", credit_limit=100000, is_verified=True,
    )
    db.session.add(biz)

    # ── Categories
    cats_data = [
        ("Fresh Vegetables", "fresh-vegetables", "🥦", None),
        ("Fresh Fruits", "fresh-fruits", "🍎", None),
        ("Grains & Pulses", "grains-pulses", "🌾", None),
        ("Dairy & Eggs", "dairy-eggs", "🥛", None),
        ("Oils & Ghee", "oils-ghee", "🫙", None),
        ("Spices & Masala", "spices-masala", "🌶️", None),
        ("Beverages", "beverages", "☕", None),
        ("Packaged Foods", "packaged-foods", "📦", None),
    ]
    categories = {}
    for name, slug, icon, parent in cats_data:
        c = Category(name=f"{icon} {name}", slug=slug,
                     description=f"Bulk supply of {name.lower()}",
                     is_active=True, sort_order=len(categories))
        db.session.add(c)
        db.session.flush()
        categories[slug] = c

    # ── Products
    products_data = [
        ("Tomatoes (Grade A)", "fresh-vegetables", "kg", 1, 35.0, 5, [
            (50, 32.0, "Standard (50kg+)"), (100, 29.0, "Bulk (100kg+)"), (200, 26.0, "Wholesale (200kg+)")]),
        ("Onions (Nasik)", "fresh-vegetables", "kg", 1, 28.0, 5, [
            (50, 25.0, "Standard"), (100, 22.0, "Bulk"), (500, 19.0, "Wholesale")]),
        ("Potatoes", "fresh-vegetables", "kg", 1, 22.0, 5, [
            (50, 20.0, "Standard"), (200, 17.0, "Bulk")]),
        ("Alphonso Mangoes", "fresh-fruits", "dozen", 5, 450.0, 0, [
            (10, 420.0, "Standard"), (50, 390.0, "Bulk")]),
        ("Bananas (Robusta)", "fresh-fruits", "dozen", 10, 55.0, 0, [
            (50, 50.0, "Standard"), (200, 45.0, "Bulk")]),
        ("Basmati Rice (Premium)", "grains-pulses", "kg", 25, 85.0, 5, [
            (50, 78.0, "Standard"), (100, 72.0, "Bulk"), (500, 68.0, "Wholesale")]),
        ("Toor Dal", "grains-pulses", "kg", 10, 120.0, 5, [
            (50, 112.0, "Standard"), (100, 105.0, "Bulk")]),
        ("Whole Wheat Flour (Atta)", "grains-pulses", "kg", 10, 38.0, 5, [
            (50, 35.0, "Standard"), (200, 32.0, "Bulk")]),
        ("Amul Butter (500g)", "dairy-eggs", "pack", 20, 260.0, 12, [
            (50, 245.0, "Standard"), (100, 235.0, "Bulk")]),
        ("Eggs (White, Large)", "dairy-eggs", "tray (30)", 5, 210.0, 0, [
            (20, 195.0, "Standard"), (50, 185.0, "Bulk")]),
        ("Sunflower Oil (1L)", "oils-ghee", "litre", 10, 145.0, 5, [
            (50, 135.0, "Standard"), (100, 125.0, "Bulk")]),
        ("Desi Ghee (500ml)", "oils-ghee", "jar", 5, 450.0, 5, [
            (20, 420.0, "Standard"), (50, 395.0, "Bulk")]),
        ("Red Chilli Powder (100g)", "spices-masala", "pack", 50, 55.0, 5, [
            (100, 48.0, "Standard"), (500, 42.0, "Bulk")]),
        ("Turmeric Powder (100g)", "spices-masala", "pack", 50, 42.0, 5, [
            (100, 38.0, "Standard"), (500, 33.0, "Bulk")]),
        ("Tea Leaves CTC (1kg)", "beverages", "kg", 10, 380.0, 12, [
            (50, 355.0, "Standard"), (100, 335.0, "Bulk")]),
        ("Biscuits Assorted (1kg)", "packaged-foods", "kg", 20, 195.0, 12, [
            (50, 180.0, "Standard"), (100, 165.0, "Bulk")]),
    ]

    for name, cat_slug, unit, min_qty, price, tax, tiers in products_data:
        slug = name.lower().replace(" ", "-").replace("(", "").replace(")", "").replace(",", "")
        p = Product(
            name=name, slug=slug,
            category_id=categories[cat_slug].id,
            unit=unit, min_order_qty=min_qty,
            base_price=price, tax_rate=tax,
            tags=cat_slug.replace("-", ","),
            is_active=True,
        )
        db.session.add(p)
        db.session.flush()

        inv = Inventory(product_id=p.id, total_stock=1000, reorder_level=50)
        db.session.add(inv)

        for min_q, tier_price, label in tiers:
            pt = PricingTier(product_id=p.id, min_qty=min_q,
                             price_per_unit=tier_price, label=label)
            db.session.add(pt)

    # ── Delivery slots (next 14 days)
    time_slots = ["6AM - 10AM", "10AM - 2PM", "2PM - 6PM", "6PM - 9PM"]
    for i in range(14):
        d = date.today() + timedelta(days=i + 1)
        if d.weekday() < 6:  # Mon–Sat
            for t in time_slots:
                slot = DeliverySlot(date=d, time_label=t, max_orders=20)
                db.session.add(slot)

    db.session.commit()
    click.echo("✅ Database seeded successfully!")
    click.echo("   Admin: admin@bulkbasket.com / Admin@123")
    click.echo("   Buyer: buyer@freshmart.com / Buyer@123")
