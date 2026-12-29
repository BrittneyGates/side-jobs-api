from datetime import date
from decimal import Decimal, InvalidOperation

from flask import Blueprint, g, jsonify, request
from sqlalchemy.exc import IntegrityError

from .auth import jwt_required
from .extensions import db
from .models import SideJob, User

bp = Blueprint("api", __name__)


def _error_response(code: str, message: str, status: int):
    return jsonify({"code": code, "message": message}), status


@bp.get("/health")
def health():
    return {"status": "ok"}


@bp.get("/me-test")
@jwt_required
def me_test():
    user = db.session.get(User, g.current_user_id)
    if user is None:
        return _error_response("not_found", "User not found.", 404)

    if user.role != "admin":
        return _error_response("forbidden", "Admin access required.", 403)

    print("ENTERED /me-test WITH ADMIN USER:", g.current_user_id)
    return jsonify({"user_id": g.current_user_id, "role": user.role}), 200


@bp.get("/me")
@jwt_required
def get_me():
    user_id = g.current_user_id
    user = db.session.get(User, user_id)
    if user is None:
        return _error_response("not_found", "User not found.", 404)

    created_at = user.created_at.isoformat() + "Z" if user.created_at else None

    return (
        jsonify(
            {
                "id": user.id,
                "email": user.email,
                "created_at": created_at,
            }
        ),
        200,
    )


@bp.patch("/me")
@jwt_required
def update_me():
    user_id = g.current_user_id
    user = db.session.get(User, user_id)
    if user is None:
        return _error_response("not_found", "User not found.", 404)

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _error_response("validation_error", "Request body must be valid JSON.", 400)

    allowed_fields = {"email"}
    extra_fields = set(data.keys()) - allowed_fields
    if extra_fields:
        disallowed = ", ".join(sorted(extra_fields))
        return _error_response("validation_error", f"Field(s) not allowed: {disallowed}.", 400)

    if "email" not in data:
        return _error_response("validation_error", "Email is required.", 400)

    raw_email = data.get("email")
    if not isinstance(raw_email, str) or not raw_email.strip():
        return _error_response("validation_error", "Email is required.", 400)

    email = raw_email.strip().lower()
    if len(email) > 255 or "@" not in email or "." not in email.split("@", 1)[-1]:
        return _error_response("validation_error", "Email must be a valid email address.", 400)

    if email != user.email:
        existing_user = User.query.filter_by(email=email).first()
        if existing_user is not None:
            return _error_response("email_taken", "Email is already registered.", 409)
        user.email = email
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
        200,
    )


@bp.post("/jobs")
@jwt_required
def create_job():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _error_response("validation_error", "Request body must be valid JSON.", 400)

    client_name = data.get("client_name")
    job_title = data.get("job_title")
    raw_pay_amount = data.get("pay_amount")
    raw_due_date = data.get("due_date")
    status = data.get("status", "scheduled")

    if not isinstance(client_name, str) or not client_name.strip():
        return _error_response("validation_error", "client_name is required.", 400)
    if len(client_name.strip()) > 255:
        return _error_response("validation_error", "client_name must be 255 characters or fewer.", 400)

    if not isinstance(job_title, str) or not job_title.strip():
        return _error_response("validation_error", "job_title is required.", 400)
    if len(job_title.strip()) > 255:
        return _error_response("validation_error", "job_title must be 255 characters or fewer.", 400)

    if raw_pay_amount is None or isinstance(raw_pay_amount, bool):
        return _error_response("validation_error", "pay_amount is required.", 400)
    try:
        pay_amount = Decimal(str(raw_pay_amount))
    except (InvalidOperation, ValueError):
        return _error_response("validation_error", "pay_amount must be a valid number.", 400)
    if pay_amount < 0:
        return _error_response("validation_error", "pay_amount must be non-negative.", 400)

    due_date = None
    if raw_due_date is not None:
        if not isinstance(raw_due_date, str):
            return _error_response("validation_error", "due_date must be an ISO date string (YYYY-MM-DD).", 400)
        try:
            due_date = date.fromisoformat(raw_due_date.strip())
        except ValueError:
            return _error_response("validation_error", "due_date must be an ISO date string (YYYY-MM-DD).", 400)

    allowed_statuses = {"scheduled", "in_progress", "completed", "paid"}
    if not isinstance(status, str) or status not in allowed_statuses:
        return _error_response("validation_error", "status must be one of: scheduled, in_progress, completed, paid.", 400)

    job = SideJob(
        user_id=g.current_user_id,
        client_name=client_name.strip(),
        job_title=job_title.strip(),
        pay_amount=pay_amount,
        due_date=due_date,
        status=status,
    )
    db.session.add(job)
    db.session.commit()

    created_at = job.created_at.isoformat() + "Z" if job.created_at else None
    return (
        jsonify(
            {
                "id": job.id,
                "user_id": job.user_id,
                "client_name": job.client_name,
                "job_title": job.job_title,
                "pay_amount": str(job.pay_amount),
                "due_date": job.due_date.isoformat() if job.due_date else None,
                "status": job.status,
                "created_at": created_at,
            }
        ),
        201,
    )


@bp.get("/jobs")
@jwt_required
def list_jobs():
    raw_page = request.args.get("page", "1")
    raw_per_page = request.args.get("per_page", "10")

    try:
        page = int(raw_page)
    except (TypeError, ValueError):
        return _error_response("validation_error", "page must be a positive integer.", 400)
    if page <= 0:
        return _error_response("validation_error", "page must be a positive integer.", 400)

    try:
        per_page = int(raw_per_page)
    except (TypeError, ValueError):
        return _error_response("validation_error", "per_page must be a positive integer.", 400)
    if per_page <= 0 or per_page > 50:
        return _error_response("validation_error", "per_page must be between 1 and 50.", 400)

    base_query = SideJob.query.filter_by(user_id=g.current_user_id)
    total = base_query.count()
    pages = (total + per_page - 1) // per_page if total > 0 else 0

    jobs = (
        base_query.order_by(SideJob.id)
        .limit(per_page)
        .offset((page - 1) * per_page)
        .all()
    )
    items = [
        {
            "id": job.id,
            "user_id": job.user_id,
            "client_name": job.client_name,
            "job_title": job.job_title,
            "pay_amount": str(job.pay_amount),
            "due_date": job.due_date.isoformat() if job.due_date else None,
            "status": job.status,
            "created_at": job.created_at.isoformat() + "Z" if job.created_at else None,
        }
        for job in jobs
    ]
    return (
        jsonify(
            {
                "items": items,
                "page": page,
                "per_page": per_page,
                "total": total,
                "pages": pages,
            }
        ),
        200,
    )


@bp.get("/jobs/<int:job_id>")
@jwt_required
def get_job(job_id: int):
    job = db.session.get(SideJob, job_id)
    if job is None:
        return _error_response("not_found", "Job not found.", 404)
    if job.user_id != g.current_user_id:
        return _error_response("not_found", "Job not found.", 404)

    return (
        jsonify(
            {
                "id": job.id,
                "user_id": job.user_id,
                "client_name": job.client_name,
                "job_title": job.job_title,
                "pay_amount": str(job.pay_amount),
                "due_date": job.due_date.isoformat() if job.due_date else None,
                "status": job.status,
                "created_at": job.created_at.isoformat() + "Z" if job.created_at else None,
            }
        ),
        200,
    )


@bp.patch("/jobs/<int:job_id>")
@jwt_required
def update_job(job_id: int):
    job = db.session.get(SideJob, job_id)
    if job is None:
        return _error_response("not_found", "Job not found.", 404)
    if job.user_id != g.current_user_id:
        return _error_response("not_found", "Job not found.", 404)

    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return _error_response("validation_error", "Request body must be a non-empty JSON object.", 400)

    allowed_fields = {"client_name", "job_title", "pay_amount", "due_date", "status"}
    extra_fields = set(data.keys()) - allowed_fields
    if extra_fields:
        disallowed = ", ".join(sorted(extra_fields))
        return _error_response("validation_error", f"Field(s) not allowed: {disallowed}.", 400)

    if "client_name" in data:
        client_name = data["client_name"]
        if not isinstance(client_name, str) or not client_name.strip():
            return _error_response("validation_error", "client_name must be a non-empty string.", 400)
        if len(client_name.strip()) > 255:
            return _error_response("validation_error", "client_name must be 255 characters or fewer.", 400)
        job.client_name = client_name.strip()

    if "job_title" in data:
        job_title = data["job_title"]
        if not isinstance(job_title, str) or not job_title.strip():
            return _error_response("validation_error", "job_title must be a non-empty string.", 400)
        if len(job_title.strip()) > 255:
            return _error_response("validation_error", "job_title must be 255 characters or fewer.", 400)
        job.job_title = job_title.strip()

    if "pay_amount" in data:
        raw_pay_amount = data["pay_amount"]
        if raw_pay_amount is None or isinstance(raw_pay_amount, bool):
            return _error_response("validation_error", "pay_amount must be a valid number.", 400)
        try:
            pay_amount = Decimal(str(raw_pay_amount))
        except (InvalidOperation, ValueError):
            return _error_response("validation_error", "pay_amount must be a valid number.", 400)
        if pay_amount < 0:
            return _error_response("validation_error", "pay_amount must be non-negative.", 400)
        job.pay_amount = pay_amount

    if "due_date" in data:
        raw_due_date = data["due_date"]
        if raw_due_date is None:
            job.due_date = None
        else:
            if not isinstance(raw_due_date, str):
                return _error_response("validation_error", "due_date must be an ISO date string (YYYY-MM-DD).", 400)
            try:
                job.due_date = date.fromisoformat(raw_due_date.strip())
            except ValueError:
                return _error_response("validation_error", "due_date must be an ISO date string (YYYY-MM-DD).", 400)

    if "status" in data:
        status = data["status"]
        allowed_statuses = {"scheduled", "in_progress", "completed", "paid"}
        if not isinstance(status, str) or status not in allowed_statuses:
            return _error_response("validation_error", "status must be one of: scheduled, in_progress, completed, paid.", 400)
        job.status = status

    db.session.commit()

    return (
        jsonify(
            {
                "id": job.id,
                "user_id": job.user_id,
                "client_name": job.client_name,
                "job_title": job.job_title,
                "pay_amount": str(job.pay_amount),
                "due_date": job.due_date.isoformat() if job.due_date else None,
                "status": job.status,
                "created_at": job.created_at.isoformat() + "Z" if job.created_at else None,
            }
        ),
        200,
    )


@bp.delete("/jobs/<int:job_id>")
@jwt_required
def delete_job(job_id: int):
    job = db.session.get(SideJob, job_id)
    if job is None:
        return _error_response("not_found", "Job not found.", 404)
    if job.user_id != g.current_user_id:
        return _error_response("not_found", "Job not found.", 404)

    db.session.delete(job)
    db.session.commit()
    return "", 204

from . import auth_routes  # noqa: E402, F401
