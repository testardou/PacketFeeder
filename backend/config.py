import os

# Racine du projet PacketFeeder : config.py est dans backend/, on remonte d'un niveau
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Règle métier, pas un réglage d'environnement : importée directement par les schémas et les routes
ALLOWED_EXTENSIONS = {".pcap", ".pcapng"}


def _comma_separated(value):
    """Splits "a, b" into ["a", "b"], ignoring empty items."""
    return [item.strip() for item in value.split(",") if item.strip()]


def load_config():
    """
    Configuration de l'application, chargée par create_app().

    Les variables d'environnement sont lues ici, à l'appel, et pas à l'import :
    un test peut donc modifier l'environnement ou passer sa propre config à create_app({...}).
    """
    # Calculé avant le dict : UPLOAD_FOLDER en dépend
    pcaps_root = os.getenv("PCAPS_ROOT", os.path.join(PROJECT_ROOT, "pcaps"))

    return {
        # Documentation OpenAPI : fixe, ne dépend pas de l'environnement
        "API_TITLE": "PacketFeeder API",
        "API_VERSION": "v1",
        "OPENAPI_VERSION": "3.0.3",
        "OPENAPI_URL_PREFIX": "/",
        "OPENAPI_SWAGGER_UI_PATH": "/swagger-ui",
        "OPENAPI_SWAGGER_UI_URL": "https://cdn.jsdelivr.net/npm/swagger-ui-dist/",
        # Dossier racine de toutes les données PCAP (fichiers uploadés + datasets des techniques)
        "PCAPS_ROOT": pcaps_root,
        "UPLOAD_FOLDER": os.getenv("UPLOAD_FOLDER", os.path.join(pcaps_root, "pcap_files")),
        # Dossier des définitions MITRE (JSON des tactiques et des techniques)
        "MITRE_ROOT": os.getenv("MITRE_ROOT", os.path.join(PROJECT_ROOT, "mitre")),
        # Services des étapes 3 et 5 (valeurs par défaut pour le développement)
        # postgresql+psycopg : pilote psycopg 3 (sinon SQLAlchemy cherche psycopg2). Port 5433 : voir docker-compose.yml
        "DATABASE_URL": os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg://packetfeeder:packetfeeder@localhost:5433/packetfeeder",
        ),
        "REDIS_URL": os.getenv("REDIS_URL", "redis://localhost:6379/0"),
        # Taille maximale d'un upload (1000 Mo par défaut). Pas encore appliquée :
        # à brancher sur MAX_CONTENT_LENGTH dans un commit à part (renverra 413)
        "MAX_UPLOAD_SIZE": int(os.getenv("MAX_UPLOAD_SIZE", 1000 * 1024 * 1024)),
        # Origins allowed to call the API from a browser, comma-separated (default: the Vite
        # dev server). Used by CORS, Socket.IO and the origin check in create_app()
        "CORS_ORIGINS": _comma_separated(os.getenv("CORS_ORIGINS", "http://localhost:3000")),
    }
