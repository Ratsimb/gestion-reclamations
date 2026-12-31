from datetime import date, timedelta

import pytest

from app.models import Reclamation


def form(ids, **changes):
    data = {
        "title": "Erreur de facture",
        "description": "Montant incorrect",
        "priority": "elevee",
        "category_id": ids["Financière"],
    }
    data.update(changes)
    return data


def test_create(login, ids):
    response = login("user1").post(
        "/reclamations/nouvelle", data=form(ids), follow_redirects=True
    )
    page = response.text
    assert "Erreur de facture" in page and "En attente" in page and "Élevée" in page


@pytest.mark.parametrize(
    "changes",
    [
        {"title": "  "},
        {"title": "x" * 151},
        {"description": ""},
        {"priority": "inconnue"},
        {"category_id": 999},
        {"category_id": "abc"},
    ],
)
def test_create_invalid(login, ids, app, changes):
    login("user1").post("/reclamations/nouvelle", data=form(ids, **changes))
    with app.app_context():
        assert Reclamation.query.count() == 0


@pytest.mark.parametrize("name", ["agent1", "admin"])
def test_only_user_creates(login, name):
    assert login(name).get("/reclamations/nouvelle").status_code == 403


@pytest.mark.parametrize(
    "name, expected",
    [("user1", 200), ("user2", 403), ("agent1", 200), ("agent2", 403), ("admin", 200)],
)
def test_view_rights(login, reclamation, name, expected):
    client = login(name)
    assert client.get(f"/reclamations/{reclamation}").status_code == expected
    assert ("Imprimante" in client.get("/reclamations/").text) == (expected == 200)


@pytest.mark.parametrize(
    "name, expected",
    [("user1", 302), ("user2", 403), ("agent1", 403), ("admin", 302)],
)
def test_edit_and_delete_rights(login, reclamation, ids, name, expected):
    client = login(name)
    url = f"/reclamations/{reclamation}"
    assert client.post(f"{url}/modifier", data=form(ids)).status_code == expected
    assert client.post(f"{url}/supprimer").status_code == expected


def test_user_cannot_edit_once_processed(login, reclamation, ids):
    url = f"/reclamations/{reclamation}"
    login("agent1").post(f"{url}/statut", data={"status": "en_cours"})
    client = login("user1")
    assert client.post(f"{url}/modifier", data=form(ids)).status_code == 403
    assert client.post(f"{url}/supprimer").status_code == 403


@pytest.mark.parametrize("name", ["user1", "agent2", "admin"])
def test_only_assigned_agent_processes(login, reclamation, name):
    client = login(name)
    url = f"/reclamations/{reclamation}"
    assert client.post(f"{url}/statut", data={"status": "resolue"}).status_code == 403
    data = {"type": "reponse", "content": "x"}
    assert client.post(f"{url}/reponses", data=data).status_code == 403


def test_invalid_status_refused(login, reclamation, fetch):
    login("agent1").post(f"/reclamations/{reclamation}/statut", data={"status": "xxx"})
    assert fetch(Reclamation, reclamation, "status") == "en_attente"


def test_history_visible_to_user(login, reclamation):
    agent = login("agent1")
    url = f"/reclamations/{reclamation}"
    agent.post(f"{url}/reponses", data={"type": "commentaire", "content": "Pièce commandée"})
    agent.post(f"{url}/reponses", data={"type": "reponse", "content": "Imprimante réparée"})
    page = login("user1").get(url).text
    assert page.index("Pièce commandée") < page.index("Imprimante réparée")


def test_delete_with_responses(login, reclamation, fetch):
    url = f"/reclamations/{reclamation}"
    login("agent1").post(f"{url}/reponses", data={"type": "reponse", "content": "ok"})
    assert login("admin").post(f"{url}/supprimer").status_code == 302
    assert fetch(Reclamation, reclamation, "id") is None


def test_assign(login, reclamation, ids, fetch):
    url = f"/reclamations/{reclamation}/affecter"
    assert login("user1").post(url, data={"agent_id": ids["agent2"]}).status_code == 403
    admin = login("admin")
    admin.post(url, data={"agent_id": ids["user2"]})  # n'est pas un agent
    assert fetch(Reclamation, reclamation, "agent_id") == ids["agent1"]
    admin.post(url, data={"agent_id": ids["agent2"]})
    assert fetch(Reclamation, reclamation, "agent_id") == ids["agent2"]


def test_search_and_filters(login, reclamation, ids):
    client = login("user1")
    today = date.today()
    tomorrow = today + timedelta(days=1)
    cases = {
        "q=imprimante": True,
        "q=absent": False,
        "status=en_attente": True,
        "status=resolue": False,
        "priority=normale": True,
        "priority=urgente": False,
        f"category_id={ids['Technique']}": True,
        f"category_id={ids['Financière']}": False,
        f"date_from={today}&date_to={today}": True,
        f"date_from={tomorrow}": False,
    }
    for query, expected in cases.items():
        page = client.get(f"/reclamations/?{query}").text
        assert ("Imprimante en panne" in page) == expected, query
