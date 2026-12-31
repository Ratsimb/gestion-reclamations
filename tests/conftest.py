"""Base SQLite en mémoire par défaut ; TEST_DATABASE_URL permet de viser une base MySQL de test."""
import os

import pytest

from app import create_app, db
from app.models import Category, Reclamation, User

PASSWORD = "motdepasse-test"


@pytest.fixture()
def app():
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret",
            "SQLALCHEMY_DATABASE_URI": os.getenv("TEST_DATABASE_URL", "sqlite://"),
        }
    )
    with app.app_context():
        db.create_all()
        accounts = {
            "user1": "utilisateur",
            "user2": "utilisateur",
            "agent1": "agent",
            "agent2": "agent",
            "admin": "administrateur",
        }
        for name, role in accounts.items():
            user = User(name=name, email=f"{name}@example.com", role=role)
            user.set_password(PASSWORD)
            db.session.add(user)
        db.session.add_all([Category(name="Technique"), Category(name="Financière")])
        db.session.commit()
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def login(app):
    """Renvoie un client connecté avec le compte demandé."""

    def _login(name, password=PASSWORD):
        client = app.test_client()
        client.post("/login", data={"email": f"{name}@example.com", "password": password})
        return client

    return _login


@pytest.fixture()
def ids(app):
    with app.app_context():
        result = {user.name: user.id for user in User.query}
        result.update({category.name: category.id for category in Category.query})
        return result


@pytest.fixture()
def reclamation(app, ids):
    """Réclamation déposée par user1 et affectée à agent1 ; renvoie son identifiant."""
    with app.app_context():
        item = Reclamation(
            title="Imprimante en panne",
            description="Salle 12",
            user_id=ids["user1"],
            category_id=ids["Technique"],
            agent_id=ids["agent1"],
        )
        db.session.add(item)
        db.session.commit()
        return item.id


@pytest.fixture()
def fetch(app):
    """Lit un attribut directement en base."""

    def _fetch(model, item_id, attribute):
        with app.app_context():
            item = db.session.get(model, item_id)
            return None if item is None else getattr(item, attribute)

    return _fetch
