import logging
import os

from flask import Flask
from flask_cors import CORS
from flask_smorest import Api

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
    app.logger.setLevel(logging.INFO)
    handler = logging.StreamHandler()
    handler.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "[%(asctime)s] %(levelname)s in %(module)s: %(message)s"
    )
    handler.setFormatter(formatter)
    app.logger.handlers.clear()
    app.logger.addHandler(handler)
    app.logger.info("🔥 LOGGER INITIALIZED")

def _ensure_upload_folder_exists(dossier):
    os.makedirs(dossier, exist_ok=True)

def create_app(config=None):
    app = Flask(__name__)
    _configure_logger(app)
    CORS(app)
        
    app.config.update(load_config())
    if config:
        app.config.update(config)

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


    socketio.init_app(app, cors_allowed_origins="*")
    socketio.on_namespace(ReplayNamespace("/realtime"))

    return app


