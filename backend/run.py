"""
BulkBasket - Application Entry Point
Usage:
  Development: flask run
  Production:  gunicorn "run:app"
"""

import os
import click
from app import create_app, db

config = os.environ.get("FLASK_ENV", "development")
app = create_app(config)


@app.cli.command("seed")
def seed():
    """Seed the database with demo data."""
    from app.seed import seed_database
    seed_database()


@app.cli.command("create-db")
def create_db():
    """Create all database tables."""
    with app.app_context():
        db.create_all()
        click.echo("✅ Database tables created.")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=(config == "development"))
