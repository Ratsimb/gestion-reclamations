from app import create_app


def test_health(app):
    response = app.test_client().get("/health")
    assert response.status_code == 200
    assert response.json == {"status": "ok"}


def test_health_without_database():
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret",
            "SQLALCHEMY_DATABASE_URI": "sqlite:////dossier-absent/base.db",
        }
    )
    assert app.test_client().get("/health").status_code == 503
