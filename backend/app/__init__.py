import click
from flask.cli import with_appcontext
from app.commands import create_db
"""
BulkBasket - Cloud-Native B2B Grocery Supply Platform
Flask Application Factory
"""

import logging
import sys
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from prometheus_flask_exporter import PrometheusMetrics

db = SQLAlchemy()
jwt = JWTManager()
limiter = Limiter(key_func=get_remote_address)
metrics = PrometheusMetrics.for_app_factory()


def create_app(config_name: str = "development") -> Flask:
    """Application factory pattern for Flask."""
    app = Flask(__name__)

    # Load config
    from app.config import config_map
    app.config.from_object(config_map[config_name])

    # Setup structured logging
    _configure_logging(app)

    # Initialize extensions
    db.init_app(app)
    jwt.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})
    limiter.init_app(app)
    metrics.init_app(app)

    # Register blueprints
    from app.routes.auth import auth_bp
    from app.routes.products import products_bp
    from app.routes.orders import orders_bp
    from app.routes.cart import cart_bp
    from app.routes.admin import admin_bp
    from app.routes.invoices import invoices_bp
    from app.routes.delivery import delivery_bp
    from app.routes.analytics import analytics_bp
    from app.routes.health import health_bp

    app.register_blueprint(health_bp, url_prefix="/api/health")
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(products_bp, url_prefix="/api/products")
    app.register_blueprint(orders_bp, url_prefix="/api/orders")
    app.register_blueprint(cart_bp, url_prefix="/api/cart")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")
    app.register_blueprint(invoices_bp, url_prefix="/api/invoices")
    app.register_blueprint(delivery_bp, url_prefix="/api/delivery")
    app.register_blueprint(analytics_bp, url_prefix="/api/analytics")

    # Shell context
    @app.shell_context_processor
    def make_shell_context():
        return {"db": db, "app": app}

    return app


def _configure_logging(app: Flask) -> None:
    """Configure structured JSON logging."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.DEBUG if app.config.get("DEBUG") else logging.INFO)
    formatter = logging.Formatter(
        '{"time": "%(asctime)s", "level": "%(levelname)s", '
        '"module": "%(module)s", "message": "%(message)s"}'
    )
    handler.setFormatter(formatter)
    app.logger.addHandler(handler)
    app.logger.setLevel(logging.DEBUG if app.config.get("DEBUG") else logging.INFO)
from app.seed import seed_command

def create_app():
    app = Flask(__name__)
    
    # existing config...

    app.cli.add_command(seed_command)

    return app
@click.command("create-db")
@with_appcontext
def create_db():
    db.create_all()
    from app.seed import seed_command
from app.seed import create_db   # 👈 add this

def create_app():
    app = Flask(__name__)

    # existing config...

    app.cli.add_command(seed_command)
    app.cli.add_command(create_db)   # 👈 REQUIRED
    app.cli.add_command(create_db)
    return app