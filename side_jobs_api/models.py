from werkzeug.security import check_password_hash

from .extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), nullable=False, default="user", server_default="user")
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.now())

    def check_password(self, candidate_password: str) -> bool:
        return check_password_hash(self.password_hash, candidate_password)
