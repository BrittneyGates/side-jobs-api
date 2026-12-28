from functools import wraps

import jwt
from flask import current_app, g, jsonify, request


def _auth_error(code: str, message: str, status: int = 401):
    return jsonify({"code": code, "message": message}), status


def jwt_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        parts = auth_header.split()

        if len(parts) != 2 or parts[0].lower() != "bearer":
            return _auth_error("missing_token", "Authorization header must be 'Bearer <token>'.")

        token = parts[1]
        secret_key = current_app.config["JWT_SECRET_KEY"]
        algorithm = current_app.config["JWT_ALGORITHM"]

        try:
            payload = jwt.decode(
                token,
                secret_key,
                algorithms=[algorithm],
                options={"require": ["exp", "sub"]},
            )
            user_id = int(payload["sub"])
        except jwt.ExpiredSignatureError:
            return _auth_error("token_expired", "Token has expired.")
        except (jwt.InvalidTokenError, ValueError, TypeError):
            return _auth_error("invalid_token", "Invalid token.")

        g.current_user_id = user_id
        return fn(*args, **kwargs)

    return wrapper
