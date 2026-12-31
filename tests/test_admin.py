import re

import pytest

from app.models import Category, User


@pytest.mark.parametrize("path", ["/admin/", "/admin/utilisateurs", "/admin/categories"])
@pytest.mark.parametrize("name, expected", [("user1", 403), ("agent1", 403), ("admin", 200)])
def test_admin_pages(login, path, name, expected):
    assert login(name).get(path).status_code == expected


def test_dashboard_counts(login, reclamation):
    login("agent1").post(f"/reclamations/{reclamation}/statut", data={"status": "resolue"})
    page = login("admin").get("/admin/").text
    # total, en attente, en cours, résolues, rejetées
    assert re.findall(r'<div class="h2">(\d+)</div>', page) == ["1", "0", "0", "1", "0"]


def test_manage_user(login, app):
    admin = login("admin")
    data = {
        "name": "Nouveau",
        "email": "nouveau@example.com",
        "role": "agent",
        "password": "motdepasse-test",
    }
    admin.post("/admin/utilisateurs/nouveau", data=data)
    assert login("nouveau").get("/reclamations/").status_code == 200
    with app.app_context():
        user_id = User.query.filter_by(email="nouveau@example.com").one().id
    # Un mot de passe vide conserve l'ancien.
    admin.post(f"/admin/utilisateurs/{user_id}/modifier", data=data | {"name": "X", "password": ""})
    assert login("nouveau").get("/reclamations/").status_code == 200
    admin.post(f"/admin/utilisateurs/{user_id}/supprimer")
    with app.app_context():
        assert db_get(User, user_id) is None


@pytest.mark.parametrize(
    "changes",
    [{"email": "invalide"}, {"email": "user1@example.com"}, {"role": "x"}, {"password": "court"}],
)
def test_invalid_user_refused(login, app, changes):
    data = {"name": "N", "email": "n@example.com", "role": "agent", "password": "motdepasse-test"}
    login("admin").post("/admin/utilisateurs/nouveau", data=data | changes)
    with app.app_context():
        assert User.query.count() == 5


def test_linked_records_are_protected(login, reclamation, ids, fetch):
    admin = login("admin")
    admin.post(f"/admin/utilisateurs/{ids['user1']}/supprimer")
    admin.post(f"/admin/categories/{ids['Technique']}/supprimer")
    admin.post(f"/admin/utilisateurs/{ids['admin']}/supprimer")
    assert fetch(User, ids["user1"], "id") is not None
    assert fetch(Category, ids["Technique"], "id") is not None
    assert fetch(User, ids["admin"], "id") is not None


def test_manage_category(login, ids, fetch):
    admin = login("admin")
    category_id = ids["Financière"]
    admin.post(f"/admin/categories/{category_id}/modifier", data={"name": "Technique"})
    assert fetch(Category, category_id, "name") == "Financière"  # doublon refusé
    admin.post(f"/admin/categories/{category_id}/modifier", data={"name": "Pédagogique"})
    assert fetch(Category, category_id, "name") == "Pédagogique"
    admin.post(f"/admin/categories/{category_id}/supprimer")
    assert fetch(Category, category_id, "id") is None


def db_get(model, item_id):
    from app import db

    return db.session.get(model, item_id)
