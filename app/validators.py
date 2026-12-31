"""Validation côté serveur des données reçues des formulaires.

Chaque fonction renvoie (données nettoyées, liste d'erreurs).
"""
from datetime import date

from email_validator import EmailNotValidError, validate_email

from app import db
from app.models import PRIORITIES, ROLES, Category, User

PASSWORD_MIN_LENGTH = 8


def to_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def to_date(value):
    try:
        return date.fromisoformat(value or "")
    except ValueError:
        return None


def required_text(form, field, label, max_length, errors):
    value = form.get(field, "").strip()
    if not value:
        errors.append(f"Le champ « {label} » est obligatoire.")
    elif len(value) > max_length:
        errors.append(f"Le champ « {label} » est limité à {max_length} caractères.")
    return value


def validate_reclamation(form):
    errors = []
    data = {
        "title": required_text(form, "title", "Titre", 150, errors),
        "description": required_text(form, "description", "Description", 5000, errors),
        "priority": form.get("priority", ""),
        "category_id": to_int(form.get("category_id")),
    }
    if data["priority"] not in PRIORITIES:
        errors.append("La priorité choisie est invalide.")
    if data["category_id"] is None or db.session.get(Category, data["category_id"]) is None:
        errors.append("La catégorie choisie est invalide.")
    return data, errors


def validate_category(form, category=None):
    errors = []
    data = {
        "name": required_text(form, "name", "Nom", 100, errors),
        "description": form.get("description", "").strip(),
    }
    if len(data["description"]) > 255:
        errors.append("Le champ « Description » est limité à 255 caractères.")
    existing = Category.query.filter_by(name=data["name"]).first()
    if existing and existing is not category:
        errors.append("Une catégorie porte déjà ce nom.")
    return data, errors


def validate_user(form, user=None):
    """Pour une modification, un mot de passe vide conserve l'ancien."""
    errors = []
    data = {
        "name": required_text(form, "name", "Nom", 100, errors),
        "email": required_text(form, "email", "E-mail", 150, errors).lower(),
        "role": form.get("role", ""),
    }
    password = form.get("password", "")
    if data["email"]:
        try:
            validate_email(data["email"], check_deliverability=False)
        except EmailNotValidError:
            errors.append("L'adresse e-mail est invalide.")
        existing = User.query.filter_by(email=data["email"]).first()
        if existing and existing is not user:
            errors.append("Un compte utilise déjà cette adresse e-mail.")
    if data["role"] not in ROLES:
        errors.append("Le rôle choisi est invalide.")
    if (user is None or password) and len(password) < PASSWORD_MIN_LENGTH:
        errors.append(f"Le mot de passe doit contenir au moins {PASSWORD_MIN_LENGTH} caractères.")
    return data, password, errors
