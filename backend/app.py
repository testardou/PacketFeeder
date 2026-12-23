import logging
import os

from flask import Flask, request
from flask_cors import CORS
from flask_smorest import Api, abort

from backend.config import load_config
from backend.db import init_db
from backend.extension import socketio
from backend.interfaces.routes import interfaces_bp
from backend.mitre.routes import mitre_bp
from backend.pcaps.routes import pcaps_bp
from backend.routes.replay_faster import replay_faster_bp
from backend.routes.replay_fastest import replay_fastest_bp
from backend.routes.replay_realtime import replay_realtime_bp
from backend.routes.replay_scenario import replay_scenario_bp
from backend.routes.replay_step import replay_step_bp
from backend.runs.routes import runs_bp
from backend.scenarios.routes import scenarios_bp
from backend.sockets.realtime import ReplayNamespace


def _configure_logger(app):
    handler = logging.StreamHandler()
    handler.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "[%(asctime)s] %(levelname)s in %(module)s: %(message)s"
    )
    handler.setFormatter(formatter)

    # Le handler est posé sur le logger parent "backend" : app.logger ("backend.app") et les
    # loggers de module (backend.runs.service, backend.replay.replay_loop...) remontent tous jusqu'à lui
    backend_logger = logging.getLogger("backend")
    backend_logger.setLevel(logging.INFO)
    backend_logger.handlers.clear()
    backend_logger.addHandler(handler)

    # Plus de handler propre à app.logger : sinon chaque ligne s'afficherait deux fois
    app.logger.setLevel(logging.INFO)
    app.logger.handlers.clear()
    app.logger.info("🔥 LOGGER INITIALIZED")

def _ensure_upload_folder_exists(dossier):
    os.makedirs(dossier, exist_ok=True)


def _refuse_foreign_origins(app):
    """
    Refuses any browser request sent from another site, before it reaches a route.

    CORS only stops a page from reading the response: a plain HTML form posted to
    /api/runs would still start a replay. Browsers send an Origin header with every
    cross-site request, forms included. Requests without one (curl, npm run api) and
    same-origin ones (Swagger UI) pass. Socket.IO does its own check (cors_allowed_origins).
    """
    @app.before_request
    def check_origin():
        origin = request.headers.get("Origin")
        if origin is None:
            return None
        own_origin = request.host_url.rstrip("/")
        if origin == own_origin or origin in app.config["CORS_ORIGINS"]:
            return None
        abort(403, message="Origin not allowed")


def create_app(config=None):
    app = Flask(__name__)
    _configure_logger(app)

    app.config.update(load_config())
    if config:
        app.config.update(config)

    # After the config: the allowed origins come from it
    CORS(app, origins=app.config["CORS_ORIGINS"])
    _refuse_foreign_origins(app)

    _ensure_upload_folder_exists(app.config['UPLOAD_FOLDER'])
    init_db(app)

    api = Api(app)

    api.register_blueprint(pcaps_bp)
    api.register_blueprint(runs_bp)
    api.register_blueprint(mitre_bp)
    api.register_blueprint(scenarios_bp)
    api.register_blueprint(interfaces_bp)

    api.register_blueprint(replay_realtime_bp)
    api.register_blueprint(replay_faster_bp)
    api.register_blueprint(replay_fastest_bp)
    api.register_blueprint(replay_step_bp)
    api.register_blueprint(replay_scenario_bp)


    socketio.init_app(app, cors_allowed_origins=app.config["CORS_ORIGINS"])
    socketio.on_namespace(ReplayNamespace("/realtime"))

    return app


