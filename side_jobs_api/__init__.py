from dotenv import load_dotenv

load_dotenv()

from flask import Flask, jsonify
from .config import config_by_name
from .extensions import db, migrate


def _json_error(code: str, message: str, status: int):
    return jsonify({"code": code, "message": message}), status


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(400)
    def bad_request(_error):
        return _json_error("validation_error", "Bad request.", 400)

    @app.errorhandler(401)
    def unauthorized(_error):
        return _json_error("unauthorized", "Authentication required.", 401)

    @app.errorhandler(403)
    def forbidden(_error):
        return _json_error("forbidden", "Forbidden.", 403)

    @app.errorhandler(404)
    def not_found(_error):
        return _json_error("not_found", "Not found.", 404)

    @app.errorhandler(405)
    def method_not_allowed(_error):
        return _json_error("method_not_allowed", "Method not allowed.", 405)

    @app.errorhandler(500)
    def internal_server_error(_error):
        return _json_error("internal_server_error", "Internal server error.", 500)


def create_app(config_name="development"):
    app = Flask(__name__)

    config_class = config_by_name.get(config_name)
    if config_class is None:
        raise ValueError(f"Unknown config_name: {config_name!r}")

    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)

    from . import models  # noqa: F401

    from .api import bp as api_bp
    app.register_blueprint(api_bp)

    register_error_handlers(app)

    return app
