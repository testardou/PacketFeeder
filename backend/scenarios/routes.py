"""
Routes for scenarios: infos of all PCAPs in a scenario, import and export.
"""

import io
import json

from flask import current_app, jsonify, request, send_file
from flask_smorest import Blueprint, abort

from backend.utils.validate_file_path import validate_file_path_auto
from core.pcap.export_scenario import build_scenario_export, safe_export_filename
from core.pcap.import_scenario import resolve_scenario_import
from core.pcap.scenario_infos import scenario_infos

scenarios_bp = Blueprint("scenarios", __name__, url_prefix="/api")


@scenarios_bp.route("/scenarios/infos", methods=["POST"])
def get_scenario_infos():
    """
    Return pcap_infos for each PCAP in the scenario, plus an aggregated "all" result.

    Expects JSON body:
    {
        "items": [
            {"type": "pcap", "pcap_file": "path/to/file.pcap"},
            {"type": "sleep", "duration": 5},
            ...
        ]
    }
    """
    current_app.logger.info("Scenario infos request received")

    data = request.get_json(silent=True)
    if not data or "items" not in data:
        return jsonify({"error": "Missing 'items' in request body"}), 400

    items = data["items"]
    if not isinstance(items, list) or len(items) == 0:
        return jsonify({"error": "'items' must be a non-empty array"}), 400
    for i, item in enumerate(items):
        item_type = item.get("type")

        if item_type == "pcap":
            pcap_file = item.get("pcap_file")
            if not pcap_file:
                return jsonify({"error": f"Item {i}: missing 'pcap_file'"}), 400
            file_path, err = validate_file_path_auto(pcap_file)
            if err:
                response, status = err
                return jsonify(
                    {"error": f"Item {i}: {response.get_json().get('error', 'invalid file')}"}
                ), status
            item["file_path"] = file_path

        elif item_type == "sleep":
            duration = item.get("duration")
            if duration is None or not isinstance(duration, (int, float)) or duration < 0:
                return jsonify(
                    {"error": f"Item {i}: 'duration' must be a non-negative number"}
                ), 400

        else:
            return jsonify({"error": f"Item {i}: unknown type '{item_type}'"}), 400

    result = scenario_infos(items)

    if not result["per_pcap"]:
        return jsonify({"error": "No valid PCAPs found in the scenario"}), 400

    return jsonify(result)


@scenarios_bp.route("/scenarios/import", methods=["POST"])
def import_scenario():
    """
    Resolve an imported scenario by loading each technique + matching dataset.

    Expects JSON body:
    {
        "items": [
            {"type": "sleep", "duration": 5},
            {"type": "pcap", "techniqueId": "T1003.001", "tacticId": "TA0006", "file_path": "pcaps/..."},
            ...
        ]
    }

    Returns:
    {
        "items": [...resolved items...],
        "missing": [...techniqueIds not found...]
    }
    """
    current_app.logger.info("Import scenario request received")

    data = request.get_json(silent=True)
    if not data or "items" not in data:
        return jsonify({"error": "Missing 'items' in request body"}), 400

    items = data["items"]
    if not isinstance(items, list):
        return jsonify({"error": "'items' must be an array"}), 400

    try:
        result = resolve_scenario_import(items)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    current_app.logger.info(
        "Import scenario: %d resolved, %d missing", len(result["items"]), len(result["missing"])
    )
    return jsonify(result)


@scenarios_bp.route("/scenarios/export", methods=["POST"])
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

    current_app.logger.info(
        "Export scenario: %d items, filename=%s", len(content["items"]), download_name
    )

    return send_file(
        buffer,
        mimetype="application/json",
        as_attachment=True,
        download_name=download_name,
    )
