from dotenv import load_dotenv

load_dotenv()

from flask import Flask
from .config import config_by_name
from .extensions import db, migrate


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

    return app
