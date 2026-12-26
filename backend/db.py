"""
Accès à la base de données : SQLAlchemy 2 utilisé directement (sans Flask-SQLAlchemy),
pour que le worker Celery de l'étape 5 puisse s'en servir sans application Flask.
"""

from sqlalchemy import MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# Noms prévisibles pour les contraintes (index, unique, clé étrangère...).
# Sans ça, Postgres invente des noms, et Alembic ne sait plus les retrouver pour les modifier.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """
    Classe mère de tous les modèles (Run...).
    Base.metadata recense leurs tables : c'est ce qu'Alembic compare à la base.
    """

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def init_db(app):
    """
    Crée le moteur et la fabrique de sessions, et les range dans app.extensions.
    Aucune connexion n'est ouverte ici : la première se fait à la première requête SQL.
    """
    engine = create_engine(
        app.config["DATABASE_URL"],
        # Teste la connexion avant de la sortir du pool : évite une erreur si Postgres a redémarré
        pool_pre_ping=True,
    )
    app.extensions["db_engine"] = engine
    app.extensions["db_session_factory"] = sessionmaker(
        bind=engine,
        # Les objets restent lisibles après commit(), sans nouvelle requête SQL
        expire_on_commit=False,
    )
