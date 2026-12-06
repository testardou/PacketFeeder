"""
Route for exporting a scenario as a downloadable JSON file.
"""
import io
import json
from flask import request, send_file, current_app
from flask_smorest import Blueprint, abort
from core.pcap.export_scenario import build_scenario_export, safe_export_filename

export_scenario_bp = Blueprint("export_scenario", __name__, url_prefix="/api")


@export_scenario_bp.route("/export-scenario/", methods=["POST"])
def export_scenario():
    """
    Build and return a scenario JSON file as a download.

    Expects JSON body:
    {
        "name": "my-scenario",
        "items": [
            {"type": "sleep", "duration": 5},
            {"type": "pcap", "techniqueId": "T1003.001", "tacticId": "TA0006", "file_path": "pcaps/..."},
            ...
        ]
    }
    """
    current_app.logger.info("Export scenario request received")

    data = request.get_json(silent=True)
    if not data or "items" not in data:
        abort(400, message="Missing 'items' in request body")

    items = data["items"]
    name = data.get("name") or "scenario"

    if not isinstance(items, list):
        abort(400, message="'items' must be an array")

    try:
        content = build_scenario_export(name, items)
    except ValueError as e:
        abort(400, message=str(e))

    download_name = safe_export_filename(name)
    buffer = io.BytesIO(json.dumps(content, indent=2).encode("utf-8"))
    buffer.seek(0)

    current_app.logger.info("Export scenario: %d items, filename=%s", len(content["items"]), download_name)

    return send_file(
        buffer,
        mimetype="application/json",
        as_attachment=True,
        download_name=download_name,
    )
