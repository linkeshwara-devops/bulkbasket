"""BulkBasket - Health Check Routes (used by load balancers and k8s probes)"""
from flask import Blueprint, jsonify
from app import db

health_bp = Blueprint("health", __name__)


@health_bp.route("/", methods=["GET"])
def health():
    """Liveness probe."""
    return jsonify({"status": "ok", "service": "bulkbasket-api"})


@health_bp.route("/ready", methods=["GET"])
def readiness():
    """Readiness probe - checks DB connectivity."""
    try:
        db.session.execute(db.text("SELECT 1"))
        return jsonify({"status": "ready"})
    except Exception as e:
        return jsonify({"status": "not ready", "error": str(e)}), 503
