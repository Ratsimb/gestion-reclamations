"""Modèles SQLAlchemy : users, categories, reclamations, responses."""
from datetime import datetime

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app import db, login_manager

# Valeur enregistrée en base -> libellé affiché
ROLES = {
    "utilisateur": "Utilisateur",
    "agent": "Agent",
    "administrateur": "Administrateur",
}
PRIORITIES = {
    "faible": "Faible",
    "normale": "Normale",
    "elevee": "Élevée",
    "urgente": "Urgente",
}
STATUSES = {
    "en_attente": "En attente",
    "en_cours": "En cours de traitement",
    "resolue": "Résolue",
    "rejetee": "Rejetée",
}
RESPONSE_TYPES = {
    "reponse": "Réponse",
    "commentaire": "Commentaire de suivi",
}
DEFAULT_CATEGORIES = ("Technique", "Administrative", "Pédagogique", "Financière", "Autre")


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)  # empreinte, jamais le texte clair
    role = db.Column(db.String(20), nullable=False, default="utilisateur")

    reclamations = db.relationship(
        "Reclamation", foreign_keys="Reclamation.user_id", back_populates="user"
    )
    assigned_reclamations = db.relationship(
        "Reclamation", foreign_keys="Reclamation.agent_id", back_populates="agent"
    )
    responses = db.relationship("Response", back_populates="user")

    def set_password(self, plain_password):
        self.password = generate_password_hash(plain_password)

    def check_password(self, plain_password):
        return check_password_hash(self.password, plain_password)


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.String(255))

    reclamations = db.relationship("Reclamation", back_populates="category")


class Reclamation(db.Model):
    __tablename__ = "reclamations"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    priority = db.Column(db.String(20), nullable=False, default="normale")
    status = db.Column(db.String(20), nullable=False, default="en_attente")
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False)
    agent_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    user = db.relationship("User", foreign_keys=[user_id], back_populates="reclamations")
    agent = db.relationship(
        "User", foreign_keys=[agent_id], back_populates="assigned_reclamations"
    )
    category = db.relationship("Category", back_populates="reclamations")
    responses = db.relationship(
        "Response",
        back_populates="reclamation",
        cascade="all, delete-orphan",
        order_by="Response.id",
    )


class Response(db.Model):
    __tablename__ = "responses"

    id = db.Column(db.Integer, primary_key=True)
    type = db.Column(db.String(20), nullable=False, default="reponse")
    content = db.Column(db.Text, nullable=False)
    reclamation_id = db.Column(db.Integer, db.ForeignKey("reclamations.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    reclamation = db.relationship("Reclamation", back_populates="responses")
    user = db.relationship("User", back_populates="responses")


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))
