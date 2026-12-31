"""Fabrique de l'application Flask."""
from flask import Flask, render_template
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from config import Config

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Veuillez vous connecter pour accéder à cette page."
login_manager.login_message_category = "warning"


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    for key in ("SECRET_KEY", "SQLALCHEMY_DATABASE_URI"):
        if not app.config.get(key):
            raise RuntimeError(
                f"{key} n'est pas défini : copier .env.example vers .env et le compléter."
            )

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)

    from app import models
    from app.commands import register_commands
    from app.routes.admin import bp as admin_bp
    from app.routes.auth import bp as auth_bp
    from app.routes.reclamations import bp as reclamations_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(reclamations_bp)
    app.register_blueprint(admin_bp)
    register_commands(app)

    @app.get("/health")
    def health():
        """Contrôle de santé : l'application répond et la base est joignable."""
        try:
            db.session.execute(text("SELECT 1"))
        except SQLAlchemyError:
            app.logger.exception("Base de données injoignable")
            return {"status": "error"}, 503
        return {"status": "ok"}

    @app.context_processor
    def inject_labels():
        return {
            "ROLES": models.ROLES,
            "PRIORITIES": models.PRIORITIES,
            "STATUSES": models.STATUSES,
            "RESPONSE_TYPES": models.RESPONSE_TYPES,
        }

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("error.html", code=403, message="Accès refusé."), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("error.html", code=404, message="Page introuvable."), 404

    return app
