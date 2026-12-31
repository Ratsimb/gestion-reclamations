"""Administration : tableau de bord, utilisateurs et catégories."""
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import func

from app import db
from app.models import STATUSES, Category, Reclamation, User
from app.permissions import role_required
from app.validators import validate_category, validate_user

bp = Blueprint("admin", __name__, url_prefix="/admin")


def flash_errors(errors):
    for error in errors:
        flash(error, "danger")


@bp.get("/")
@role_required("administrateur")
def dashboard():
    rows = (
        db.session.query(Reclamation.status, func.count(Reclamation.id))
        .group_by(Reclamation.status)
        .all()
    )
    found = {status: count for status, count in rows}
    counts = {status: found.get(status, 0) for status in STATUSES}
    return render_template("admin/dashboard.html", counts=counts, total=sum(counts.values()))


# --- Utilisateurs ---


@bp.get("/utilisateurs")
@role_required("administrateur")
def users():
    return render_template("admin/users.html", users=User.query.order_by(User.name).all())


@bp.route("/utilisateurs/nouveau", methods=["GET", "POST"])
@role_required("administrateur")
def create_user():
    if request.method == "POST":
        data, password, errors = validate_user(request.form)
        if not errors:
            user = User(**data)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash("Utilisateur créé.", "success")
            return redirect(url_for("admin.users"))
        flash_errors(errors)
    return render_template("admin/user_form.html", user=None)


@bp.route("/utilisateurs/<int:user_id>/modifier", methods=["GET", "POST"])
@role_required("administrateur")
def edit_user(user_id):
    user = db.get_or_404(User, user_id)
    if request.method == "POST":
        data, password, errors = validate_user(request.form, user)
        if data["role"] != user.role:
            if user.id == current_user.id:
                errors.append("Vous ne pouvez pas modifier votre propre rôle.")
            elif user.reclamations or user.assigned_reclamations:
                errors.append("Rôle non modifiable : des réclamations sont liées à ce compte.")
        if not errors:
            for field, value in data.items():
                setattr(user, field, value)
            if password:
                user.set_password(password)
            db.session.commit()
            flash("Utilisateur modifié.", "success")
            return redirect(url_for("admin.users"))
        flash_errors(errors)
    return render_template("admin/user_form.html", user=user)


@bp.post("/utilisateurs/<int:user_id>/supprimer")
@role_required("administrateur")
def delete_user(user_id):
    user = db.get_or_404(User, user_id)
    if user.id == current_user.id:
        flash("Vous ne pouvez pas supprimer votre propre compte.", "danger")
    elif user.reclamations or user.assigned_reclamations or user.responses:
        flash("Suppression impossible : des données sont liées à ce compte.", "danger")
    else:
        db.session.delete(user)
        db.session.commit()
        flash("Utilisateur supprimé.", "success")
    return redirect(url_for("admin.users"))


# --- Catégories ---


@bp.get("/categories")
@role_required("administrateur")
def categories():
    return render_template(
        "admin/categories.html", categories=Category.query.order_by(Category.name).all()
    )


@bp.route("/categories/nouvelle", methods=["GET", "POST"])
@role_required("administrateur")
def create_category():
    if request.method == "POST":
        data, errors = validate_category(request.form)
        if not errors:
            db.session.add(Category(**data))
            db.session.commit()
            flash("Catégorie créée.", "success")
            return redirect(url_for("admin.categories"))
        flash_errors(errors)
    return render_template("admin/category_form.html", category=None)


@bp.route("/categories/<int:category_id>/modifier", methods=["GET", "POST"])
@role_required("administrateur")
def edit_category(category_id):
    category = db.get_or_404(Category, category_id)
    if request.method == "POST":
        data, errors = validate_category(request.form, category)
        if not errors:
            category.name = data["name"]
            category.description = data["description"]
            db.session.commit()
            flash("Catégorie modifiée.", "success")
            return redirect(url_for("admin.categories"))
        flash_errors(errors)
    return render_template("admin/category_form.html", category=category)


@bp.post("/categories/<int:category_id>/supprimer")
@role_required("administrateur")
def delete_category(category_id):
    category = db.get_or_404(Category, category_id)
    if category.reclamations:
        flash("Suppression impossible : des réclamations utilisent cette catégorie.", "danger")
    else:
        db.session.delete(category)
        db.session.commit()
        flash("Catégorie supprimée.", "success")
    return redirect(url_for("admin.categories"))
