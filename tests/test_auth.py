from app.models import User
from tests.conftest import PASSWORD


def test_login_required(app):
    response = app.test_client().get("/reclamations/")
    assert response.status_code == 302
    assert "/login" in response.location


def test_login_and_logout(login):
    client = login("user1")
    assert client.get("/reclamations/").status_code == 200
    client.post("/logout")
    assert client.get("/reclamations/").status_code == 302


def test_wrong_password(login):
    assert login("user1", "mauvais").get("/reclamations/").status_code == 302


def test_password_is_hashed(ids, fetch):
    assert PASSWORD not in fetch(User, ids["user1"], "password")
