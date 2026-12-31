"""Règles d'accès, regroupées ici pour être vérifiées côté serveur."""
from functools import wraps

from flask import abort
from flask_login import current_user, login_required

from app.models import Reclamation


def role_required(*roles):
    """Réserve une route aux rôles indiqués (connexion obligatoire)."""

    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if current_user.role not in roles:
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator


def visible_reclamations(user):
    """Requête limitée aux réclamations que l'utilisateur a le droit de voir."""
    query = Reclamation.query
    if user.role == "administrateur":
        return query
    if user.role == "agent":
        return query.filter(Reclamation.agent_id == user.id)
    return query.filter(Reclamation.user_id == user.id)


def can_view(user, reclamation):
    if user.role == "administrateur":
        return True
    if user.role == "agent":
        return reclamation.agent_id == user.id
    return reclamation.user_id == user.id


def can_edit(user, reclamation):
    """Modification et suppression : administrateur, ou auteur tant que « en attente »."""
    if user.role == "administrateur":
        return True
    return (
        user.role == "utilisateur"
        and reclamation.user_id == user.id
        and reclamation.status == "en_attente"
    )


def can_process(user, reclamation):
    """Répondre, commenter et changer le statut : agent affecté uniquement."""
    return user.role == "agent" and reclamation.agent_id == user.id
