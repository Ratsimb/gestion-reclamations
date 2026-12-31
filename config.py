"""Configuration lue dans les variables d'environnement (fichier .env en local)."""
import os

from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # Vérifie la connexion avant usage : utile après un redémarrage de MySQL.
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    # Le cookie de session n'est pas envoyé par les formulaires d'un autre site.
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_HTTPONLY = True
