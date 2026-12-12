from flask import current_app
from flask_smorest import Blueprint, abort

from backend.runs.exceptions import PcapNotFound, RunError
from backend.runs.schemas import ReplayFormSchema
from backend.runs.service import RunsService
from core.utils.rewrite_params import REWRITE_KEY_TO_PARAM

runs_bp = Blueprint('runs', __name__, url_prefix='/api')

# Le service est sans état : une seule instance, partagée par toutes les requêtes
service = RunsService()


@runs_bp.route('/runs', methods=["POST"])
@runs_bp.arguments(ReplayFormSchema, location='form')
def run(form):
    """
    Start a replay of a PCAP file (realtime, faster or fastest).

    Raises:
        400: If the file path, index or range is invalid, or the PCAP can't be read
        404: If the PCAP file doesn't exist
        422: If the form is invalid (ReplayFormSchema)
    """
    # Les règles absentes du formulaire ne sont pas dans le dict ; les présentes sont déjà des dicts
    rewrites = {key: form[key] for key in REWRITE_KEY_TO_PARAM if key in form}

    try:
        result = service.start_run(
            form["file"],
            form["iface"],
            form["sid"],
            form["mode"],
            index=form.get("index"),
            range_=form.get("range"),
            rewrites=rewrites,
        )
    except PcapNotFound as e:
        current_app.logger.warning("PCAP not found: %s", e.file)
        abort(404, message=e.message)
    except RunError as e:
        # Toutes les autres erreurs métier : la requête est refusée, le message est sûr à montrer
        current_app.logger.warning("Run refused (%s): %s", e.code, e.message)
        abort(400, message=e.message)

    return {"message": "Replay started", **result}
