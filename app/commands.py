"""Commandes d'initialisation : catégories du cahier des charges et premier administrateur."""
import click

from app import db
from app.models import DEFAULT_CATEGORIES, Category, User
from app.validators import validate_user


def register_commands(app):
    @app.cli.command("init-categories")
    def init_categories():
        """Ajoute les catégories prévues par le cahier des charges."""
        for name in DEFAULT_CATEGORIES:
            if not Category.query.filter_by(name=name).first():
                db.session.add(Category(name=name))
        db.session.commit()
        click.echo("Catégories initialisées.")

    @app.cli.command("create-admin")
    @click.option("--name", prompt="Nom")
    @click.option("--email", prompt="E-mail")
    @click.option("--password", prompt="Mot de passe", hide_input=True, confirmation_prompt=True)
    def create_admin(name, email, password):
        """Crée un compte administrateur."""
        form = {"name": name, "email": email, "password": password, "role": "administrateur"}
        data, password, errors = validate_user(form)
        if errors:
            raise click.ClickException(" ".join(errors))
        user = User(**data)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        click.echo(f"Administrateur créé : {user.email}")
