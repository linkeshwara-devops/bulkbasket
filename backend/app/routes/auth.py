"""
BulkBasket - Authentication Routes
Handles registration, login, token refresh, and profile.
"""

from datetime import datetime
from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token, create_refresh_token,
    jwt_required, get_jwt_identity, get_jwt
)
from werkzeug.security import generate_password_hash, check_password_hash
from app import db, limiter
from app.models import User, Business, UserRole

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["POST"])
@limiter.limit("10 per hour")
def register():
    """Register a new buyer account with business details."""
    data = request.get_json()
    required = ["email", "password", "first_name", "last_name", "business_name"]
    for field in required:
        if not data.get(field):
            return jsonify({"error": f"'{field}' is required"}), 400

    if User.query.filter_by(email=data["email"].lower()).first():
        return jsonify({"error": "Email already registered"}), 409

    user = User(
        email=data["email"].lower().strip(),
        password_hash=generate_password_hash(data["password"]),
        first_name=data["first_name"].strip(),
        last_name=data["last_name"].strip(),
        phone=data.get("phone"),
        role=UserRole.BUYER,
    )
    db.session.add(user)
    db.session.flush()  # get user.id before commit

    business = Business(
        owner_id=user.id,
        name=data["business_name"].strip(),
        business_type=data.get("business_type", "Retailer"),
        city=data.get("city"),
        state=data.get("state"),
        gst_number=data.get("gst_number"),
    )
    db.session.add(business)
    db.session.commit()

    access_token = create_access_token(identity=str(user.id),
                                       additional_claims={"role": user.role.value})
    refresh_token = create_refresh_token(identity=str(user.id))

    return jsonify({
        "message": "Account created successfully",
        "user": user.to_dict(),
        "business": business.to_dict(),
        "access_token": access_token,
        "refresh_token": refresh_token,
    }), 201


@auth_bp.route("/login", methods=["POST"])
@limiter.limit("20 per hour")
def login():
    """Authenticate and return JWT tokens."""
    data = request.get_json()
    if not data.get("email") or not data.get("password"):
        return jsonify({"error": "Email and password required"}), 400

    user = User.query.filter_by(email=data["email"].lower()).first()
    if not user or not check_password_hash(user.password_hash, data["password"]):
        return jsonify({"error": "Invalid credentials"}), 401

    if not user.is_active:
        return jsonify({"error": "Account is deactivated"}), 403

    user.last_login = datetime.utcnow()
    db.session.commit()

    access_token = create_access_token(identity=str(user.id),
                                       additional_claims={"role": user.role.value})
    refresh_token = create_refresh_token(identity=str(user.id))

    return jsonify({
        "user": user.to_dict(),
        "business": user.business.to_dict() if user.business else None,
        "access_token": access_token,
        "refresh_token": refresh_token,
    })


@auth_bp.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    """Issue a new access token from refresh token."""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if not user or not user.is_active:
        return jsonify({"error": "User not found or inactive"}), 404

    access_token = create_access_token(identity=user_id,
                                       additional_claims={"role": user.role.value})
    return jsonify({"access_token": access_token})


@auth_bp.route("/profile", methods=["GET"])
@jwt_required()
def get_profile():
    """Return current user profile."""
    user = User.query.get(get_jwt_identity())
    if not user:
        return jsonify({"error": "User not found"}), 404
    return jsonify({
        "user": user.to_dict(),
        "business": user.business.to_dict() if user.business else None,
    })


@auth_bp.route("/profile", methods=["PUT"])
@jwt_required()
def update_profile():
    """Update profile fields."""
    user = User.query.get(get_jwt_identity())
    data = request.get_json()
    allowed = ["first_name", "last_name", "phone"]
    for field in allowed:
        if field in data:
            setattr(user, field, data[field])
    db.session.commit()
    return jsonify({"user": user.to_dict()})
