from datetime import datetime, timedelta, timezone

import jwt
from flask import current_app, jsonify, request
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash

from .api import _error_response, bp
from .extensions import db
from .models import User


@bp.post("/auth/register")
def register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _error_response("validation_error", "Request body must be valid JSON.", 400)

    raw_email = data.get("email")
    password = data.get("password")

    if not isinstance(raw_email, str) or not raw_email.strip():
        return _error_response("validation_error", "Email is required.", 400)

    email = raw_email.strip().lower()
    if len(email) > 255 or "@" not in email or "." not in email.split("@", 1)[-1]:
        return _error_response("validation_error", "Email must be a valid email address.", 400)

    if not isinstance(password, str) or not password:
        return _error_response("validation_error", "Password is required.", 400)

    if len(password) < 8:
        return _error_response("validation_error", "Password must be at least 8 characters.", 400)

    if len(password) > 255:
        return _error_response("validation_error", "Password must be 255 characters or fewer.", 400)

    existing_user = User.query.filter_by(email=email).first()
    if existing_user is not None:
        return _error_response("email_taken", "Email is already registered.", 409)

    user = User(
        email=email,
        password_hash=generate_password_hash(password, method="pbkdf2:sha256"),
    )
    db.session.add(user)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return _error_response("email_taken", "Email is already registered.", 409)

    created_at = user.created_at.isoformat() + "Z" if user.created_at else None

    return (
        jsonify(
            {
                "id": user.id,
                "email": user.email,
                "created_at": created_at,
            }
        ),
        201,
    )


@bp.post("/auth/login")
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _error_response("validation_error", "Request body must be valid JSON.", 400)

    raw_email = data.get("email")
    password = data.get("password")

    if not isinstance(raw_email, str) or not raw_email.strip():
        return _error_response("validation_error", "Email is required.", 400)

    if not isinstance(password, str) or not password:
        return _error_response("validation_error", "Password is required.", 400)

    email = raw_email.strip().lower()
    user = User.query.filter_by(email=email).first()
    if user is None or not user.check_password(password):
        return _error_response("invalid_credentials", "Invalid email or password.", 401)

    secret_key = current_app.config["JWT_SECRET_KEY"]
    algorithm = current_app.config["JWT_ALGORITHM"]
    expires_minutes = current_app.config["JWT_ACCESS_TOKEN_EXPIRES_MINUTES"]

    exp = datetime.now(timezone.utc) + timedelta(minutes=expires_minutes)
    payload = {
        "sub": str(user.id),
        "role": user.role,
        "exp": exp,
    }
    access_token = jwt.encode(payload, secret_key, algorithm=algorithm)

    return (
        jsonify(
            {
                "access_token": access_token,
                "token_type": "bearer",
            }
        ),
        200,
    )
