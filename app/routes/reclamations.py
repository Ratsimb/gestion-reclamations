"""Réclamations : liste, filtres, détail, création, modification, suppression, traitement."""
from datetime import datetime, time

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_

from app import db
from app.models import PRIORITIES, RESPONSE_TYPES, STATUSES, Category, Reclamation, Response, User
from app.permissions import can_edit, can_process, can_view, role_required, visible_reclamations
from app.validators import required_text, to_date, to_int, validate_reclamation

bp = Blueprint("reclamations", __name__, url_prefix="/reclamations")


def get_or_403(reclamation_id, rule):
    reclamation = db.get_or_404(Reclamation, reclamation_id)
    if not rule(current_user, reclamation):
        abort(403)
    return reclamation


def flash_errors(errors):
    for error in errors:
        flash(error, "danger")


def categories():
    return Category.query.order_by(Category.name).all()


@bp.get("/")
@login_required
def index():
    query = visible_reclamations(current_user)
    args = request.args

    text = args.get("q", "").strip()
    if text:
        query = query.filter(
            or_(
                Reclamation.title.contains(text, autoescape=True),
                Reclamation.description.contains(text, autoescape=True),
            )
        )
    if args.get("status") in STATUSES:
        query = query.filter(Reclamation.status == args["status"])
    if args.get("priority") in PRIORITIES:
        query = query.filter(Reclamation.priority == args["priority"])
    category_id = to_int(args.get("category_id"))
    if category_id is not None:
        query = query.filter(Reclamation.category_id == category_id)
    date_from, date_to = to_date(args.get("date_from")), to_date(args.get("date_to"))
    if date_from:
        query = query.filter(Reclamation.created_at >= datetime.combine(date_from, time.min))
    if date_to:
        query = query.filter(Reclamation.created_at <= datetime.combine(date_to, time.max))

    return render_template(
        "reclamations/list.html",
        reclamations=query.order_by(Reclamation.id.desc()).all(),
        categories=categories(),
    )


@bp.route("/nouvelle", methods=["GET", "POST"])
@role_required("utilisateur")
def create():
    if request.method == "POST":
        data, errors = validate_reclamation(request.form)
        if not errors:
            reclamation = Reclamation(user_id=current_user.id, **data)
            db.session.add(reclamation)
            db.session.commit()
            flash("Réclamation enregistrée.", "success")
            return redirect(url_for("reclamations.detail", reclamation_id=reclamation.id))
        flash_errors(errors)
    return render_template("reclamations/form.html", reclamation=None, categories=categories())


@bp.get("/<int:reclamation_id>")
@login_required
def detail(reclamation_id):
    reclamation = get_or_403(reclamation_id, can_view)
    agents = []
    if current_user.role == "administrateur":
        agents = User.query.filter_by(role="agent").order_by(User.name).all()
    return render_template(
        "reclamations/detail.html",
        reclamation=reclamation,
        agents=agents,
        can_edit=can_edit(current_user, reclamation),
        can_process=can_process(current_user, reclamation),
    )


@bp.route("/<int:reclamation_id>/modifier", methods=["GET", "POST"])
@login_required
def edit(reclamation_id):
    reclamation = get_or_403(reclamation_id, can_edit)
    if request.method == "POST":
        data, errors = validate_reclamation(request.form)
        if not errors:
            for field, value in data.items():
                setattr(reclamation, field, value)
            db.session.commit()
            flash("Réclamation modifiée.", "success")
            return redirect(url_for("reclamations.detail", reclamation_id=reclamation.id))
        flash_errors(errors)
    return render_template(
        "reclamations/form.html", reclamation=reclamation, categories=categories()
    )


@bp.post("/<int:reclamation_id>/supprimer")
@login_required
def delete(reclamation_id):
    reclamation = get_or_403(reclamation_id, can_edit)
    db.session.delete(reclamation)
    db.session.commit()
    flash("Réclamation supprimée.", "success")
    return redirect(url_for("reclamations.index"))


@bp.post("/<int:reclamation_id>/affecter")
@role_required("administrateur")
def assign(reclamation_id):
    reclamation = db.get_or_404(Reclamation, reclamation_id)
    agent_id = to_int(request.form.get("agent_id"))
    agent = db.session.get(User, agent_id) if agent_id is not None else None
    if agent is None or agent.role != "agent":
        flash("L'agent choisi est invalide.", "danger")
    else:
        reclamation.agent_id = agent.id
        db.session.commit()
        flash(f"Réclamation affectée à {agent.name}.", "success")
    return redirect(url_for("reclamations.detail", reclamation_id=reclamation.id))


@bp.post("/<int:reclamation_id>/statut")
@login_required
def change_status(reclamation_id):
    reclamation = get_or_403(reclamation_id, can_process)
    status = request.form.get("status")
    if status not in STATUSES:
        flash("Le statut choisi est invalide.", "danger")
    else:
        reclamation.status = status
        db.session.commit()
        flash("Statut mis à jour.", "success")
    return redirect(url_for("reclamations.detail", reclamation_id=reclamation.id))


@bp.post("/<int:reclamation_id>/reponses")
@login_required
def add_response(reclamation_id):
    reclamation = get_or_403(reclamation_id, can_process)
    errors = []
    content = required_text(request.form, "content", "Message", 5000, errors)
    response_type = request.form.get("type")
    if response_type not in RESPONSE_TYPES:
        errors.append("Le type de message est invalide.")
    if errors:
        flash_errors(errors)
    else:
        db.session.add(
            Response(
                type=response_type,
                content=content,
                reclamation_id=reclamation.id,
                user_id=current_user.id,
            )
        )
        db.session.commit()
        flash("Message ajouté.", "success")
    return redirect(url_for("reclamations.detail", reclamation_id=reclamation.id))
