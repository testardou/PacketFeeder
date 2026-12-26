"""
Script lancé par chaque commande Alembic (revision, upgrade, downgrade...).

Il dit à Alembic deux choses :
- où est la base : DATABASE_URL, lue par load_config(), la même source que l'application ;
- à quoi elle doit ressembler : Base.metadata, le catalogue des tables déclarées par les modèles.
"""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

# Import indispensable : une table ne s'inscrit dans Base.metadata qu'à l'import de son modèle.
# Sans lui, --autogenerate croirait la table absente du code, et générerait un DROP TABLE.
import backend.runs.models  # noqa: F401
from backend.config import load_config
from backend.db import Base

config = context.config

# Configuration des logs d'Alembic (sections [logger_*] de alembic.ini)
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Ce qu'Alembic compare à la base pour générer les migrations
target_metadata = Base.metadata

DATABASE_URL = load_config()["DATABASE_URL"]


def run_migrations_offline() -> None:
    """
    Mode "hors ligne" (alembic upgrade head --sql) : n'ouvre aucune connexion,
    affiche seulement le SQL qui serait exécuté.
    """
    context.configure(
        url=DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Mode normal : se connecte à la base et applique les migrations."""
    # NullPool : une seule connexion, fermée à la fin. Pas besoin de pool pour une commande ponctuelle
    engine = create_engine(DATABASE_URL, poolclass=pool.NullPool)

    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        # Toutes les migrations d'un "upgrade" dans une transaction : Postgres sait annuler
        # un CREATE TABLE, donc un échec au milieu ne laisse pas un schéma à moitié migré
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
