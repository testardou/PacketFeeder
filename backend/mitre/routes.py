"""
Routes for managing MITRE ATT&CK pcaps.
"""
import os
import json
import re
from flask import current_app, jsonify
from flask_smorest import Blueprint, abort
from backend.config import MITRE_ROOT, PCAPS_ROOT, ALLOWED_EXTENSIONS
from backend.pcaps.schemas import PacketDetailsSchema, PacketPayloadSchema, PcapInfoSchema
from backend.utils.validate_file_path import validate_mitre_file_path
from core.pcap.import_scenario import load_technique
from core.pcap.parse_packet import parse_packet
from core.pcap.payload_packet import payload_packet
from core.pcap.pcap_infos import pcap_infos
from core.pcap.read_pcap import read_pcap

mitre_bp = Blueprint("mitre", __name__, url_prefix="/api")


@mitre_bp.route("/get-tactics/", methods=["GET"])
def get_tactics():
    """
    Get list of available tactics.
    
    Returns:
        JSON response with list of tactic files
    """
    current_app.logger.info("Get tactics request received")
    
    try:
        tactics_dir = os.path.join(MITRE_ROOT, "tactics")
        if not os.path.isdir(tactics_dir):
            return jsonify({"files": []})
        
        tactic_files = sorted(
            f for f in os.listdir(tactics_dir)
            if os.path.isfile(os.path.join(tactics_dir, f)) and f.endswith(".json")
        )
        current_app.logger.info("Found %d tactic files", len(tactic_files))
        return jsonify({"files": tactic_files})
    except Exception as e:
        current_app.logger.error("Error listing tactics: %s", str(e))
        return jsonify({"error": "Error listing tactics"}), 500


@mitre_bp.route("/get-tactic/<tactic_file>", methods=["GET"])
def get_tactic(tactic_file):
    """
    Get tactic data by filename.
    
    Args:
        tactic_file: Name of the tactic JSON file
    
    Returns:
        JSON response with tactic data
    """
    current_app.logger.info("Get tactic request: %s", tactic_file)
    
    try:
        # Security: ensure filename is safe
        tactic_file = os.path.basename(tactic_file)
        if not tactic_file.endswith(".json"):
            return jsonify({"error": "Invalid file format"}), 400
        
        tactic_path = os.path.join(MITRE_ROOT, "tactics", tactic_file)
        
        if not os.path.isfile(tactic_path):
            return jsonify({"error": "Tactic not found"}), 404
        
        # Ensure file is within tactics directory (prevent path traversal)
        tactics_dir = os.path.realpath(os.path.join(MITRE_ROOT, "tactics"))
        if not os.path.realpath(tactic_path).startswith(tactics_dir + os.sep):
            return jsonify({"error": "Invalid file path"}), 400
        
        with open(tactic_path, "r") as f:
            tactic_data = json.load(f)
        
        return jsonify(tactic_data)
    except json.JSONDecodeError:
        current_app.logger.error("Invalid JSON in tactic file: %s", tactic_file)
        return jsonify({"error": "Invalid JSON file"}), 400
    except Exception as e:
        current_app.logger.error("Error reading tactic: %s", str(e))
        return jsonify({"error": "Error reading tactic"}), 500


@mitre_bp.route("/get-technique/<technique_id>", methods=["GET"])
def get_technique(technique_id):
    """
    Get technique data by ID.
    
    Args:
        technique_id: MITRE technique ID (e.g., T1046)
    
    Returns:
        JSON response with technique data
    """
    current_app.logger.info("Get technique request: %s", technique_id)
    
    try:
        # Security: ensure technique_id is safe
        technique_id = technique_id.upper().strip()
        # Accept format T1234 or T1234.001 (sub-techniques)
        if not re.match(r'^T\d+(\.\d+)?$', technique_id):
            return jsonify({"error": "Invalid technique ID format"}), 400
        
        techniques_dir = os.path.join(MITRE_ROOT, "techniques")
        if not os.path.isdir(techniques_dir):
            return jsonify({"error": "Techniques directory not found"}), 404
        
        # Find technique file matching the ID
        technique_files = [
            f for f in os.listdir(techniques_dir)
            if f.startswith(technique_id + "_") and f.endswith(".json")
        ]
        
        if not technique_files:
            return jsonify({"error": "Technique not found"}), 404
        
        # Use the first matching file
        technique_file = technique_files[0]
        technique_path = os.path.join(techniques_dir, technique_file)
        
        # Ensure file is within techniques directory
        techniques_dir_real = os.path.realpath(techniques_dir)
        if not os.path.realpath(technique_path).startswith(techniques_dir_real + os.sep):
            return jsonify({"error": "Invalid file path"}), 400
        
        with open(technique_path, "r") as f:
            technique_data = json.load(f)
        
        return jsonify(technique_data)
    except json.JSONDecodeError:
        current_app.logger.error("Invalid JSON in technique file: %s", technique_id)
        return jsonify({"error": "Invalid JSON file"}), 400
    except Exception as e:
        current_app.logger.error("Error reading technique: %s", str(e))
        return jsonify({"error": "Error reading technique"}), 500


@mitre_bp.route("/get-technique-pcaps/<technique_id>", methods=["GET"])
def get_technique_pcaps(technique_id):
    """
    Get PCAP datasets for a specific technique.
    
    Args:
        technique_id: MITRE technique ID
    
    Returns:
        JSON response with list of PCAP datasets (new format) or files (legacy format)
    """
    current_app.logger.info("Get technique PCAPs request: %s", technique_id)
    
    try:
        # Get technique data first
        technique_id = technique_id.upper().strip()
        techniques_dir = os.path.join(MITRE_ROOT, "techniques")
        
        technique_files = [
            f for f in os.listdir(techniques_dir)
            if f.startswith(technique_id + "_") and f.endswith(".json")
        ]
        
        if not technique_files:
            return jsonify({"error": "Technique not found"}), 404
        
        technique_path = os.path.join(techniques_dir, technique_files[0])
        with open(technique_path, "r") as f:
            technique_data = json.load(f)
        
        # Check for new format with datasets
        if "datasets" in technique_data and "pcaps" in technique_data["datasets"]:
            datasets = technique_data["datasets"]["pcaps"]
            current_app.logger.info("Found %d PCAP datasets for technique %s", len(datasets), technique_id)
            return jsonify({"datasets": datasets})
        
        # Legacy format: use pcaps_path
        pcaps_path = technique_data.get("pcaps_path", "")
        if not pcaps_path:
            return jsonify({"files": [], "datasets": []})
        
        # Resolve PCAP path relative to PCAPS_ROOT
        if pcaps_path.startswith("/"):
            full_pcaps_path = pcaps_path
        else:
            stripped = pcaps_path[len("pcaps/"):] if pcaps_path.startswith("pcaps/") else pcaps_path
            full_pcaps_path = os.path.join(PCAPS_ROOT, stripped)
        
        if not os.path.isdir(full_pcaps_path):
            current_app.logger.warning("PCAP directory not found: %s", full_pcaps_path)
            return jsonify({"files": [], "datasets": []})
        
        # List PCAP files
        pcap_files = [
            f for f in os.listdir(full_pcaps_path)
            if os.path.isfile(os.path.join(full_pcaps_path, f))
            and any(f.lower().endswith(ext) for ext in ALLOWED_EXTENSIONS)
        ]
        
        current_app.logger.info("Found %d PCAP files for technique %s", len(pcap_files), technique_id)
        return jsonify({"files": pcap_files, "path": pcaps_path, "datasets": []})
    except Exception as e:
        current_app.logger.error("Error getting technique PCAPs: %s", str(e))
        return jsonify({"error": "Error getting technique PCAPs"}), 500


# --- Datasets MITRE : /api/mitre/techniques/<technique_id>/pcaps/<nom> ---
# La lecture du PCAP est dupliquée depuis pcaps/routes.py : duplication temporaire,
# elle disparaît avec la classe Pcap et les services (étape 4).


def _chemin_dataset(technique_id, nom):
    """
    Retrouve le fichier d'un dataset via le catalogue (le JSON de la technique).

    Returns:
        tuple: (file_path, None) si le dataset existe,
               ou (None, (jsonify_response, status_code)) sinon
    """
    try:
        technique_data = load_technique(technique_id)
    except ValueError:
        return None, (jsonify({"error": "Technique not found"}), 404)

    for dataset in technique_data.get("datasets", {}).get("pcaps", []):
        if os.path.basename(dataset.get("file", "")) == nom:
            # Vérifie que le chemin reste dans PCAPS_ROOT et que le fichier existe
            return validate_mitre_file_path(dataset["file"])

    return None, (jsonify({"error": "Dataset not found"}), 404)


@mitre_bp.route("/mitre/techniques/<technique_id>/pcaps/<nom>", methods=["GET"])
@mitre_bp.response(200, PcapInfoSchema)
def infos_dataset(technique_id, nom):
    """
    Get general information about a PCAP dataset of a technique.
    """
    current_app.logger.info("Dataset infos request: %s %s", technique_id, nom)

    file_path, error = _chemin_dataset(technique_id, nom)
    if error:
        return error

    try:
        packets = read_pcap(file_path)
    except Exception as e:
        current_app.logger.error("Error reading PCAP file: %s", str(e))
        abort(500, message="Error reading PCAP file")

    if len(packets) == 0:
        current_app.logger.warning("Empty PCAP: %s", file_path)
        abort(400, message="Empty PCAP")

    return pcap_infos(packets)


@mitre_bp.route("/mitre/techniques/<technique_id>/pcaps/<nom>/packets", methods=["GET"])
@mitre_bp.response(200, PacketDetailsSchema(many=True))
def packets_dataset(technique_id, nom):
    """
    Get detailed information about all packets of a PCAP dataset.
    """
    current_app.logger.info("Dataset packets request: %s %s", technique_id, nom)

    file_path, error = _chemin_dataset(technique_id, nom)
    if error:
        return error

    try:
        packets = read_pcap(file_path)
    except Exception as e:
        current_app.logger.error("Error reading PCAP file: %s", str(e))
        abort(500, message="Error reading PCAP file")

    if len(packets) == 0:
        current_app.logger.warning("Empty PCAP: %s", file_path)
        abort(400, message="Empty PCAP")

    packet_details = []
    first_timestamp = packets[0].time

    for i, pkt in enumerate(packets):
        parsed = parse_packet(pkt, i)
        if parsed:
            parsed['timestamp'] -= first_timestamp
            packet_details.append(parsed)

    return packet_details


@mitre_bp.route("/mitre/techniques/<technique_id>/pcaps/<nom>/packets/<index>/payload", methods=["GET"])
@mitre_bp.response(200, PacketPayloadSchema)
def payload_dataset(technique_id, nom, index):
    """
    Get the payload of a specific packet of a PCAP dataset.
    """
    current_app.logger.info("Dataset payload request: %s %s, packet %s", technique_id, nom, index)

    # TODO: remplacé par le schéma @bp.arguments(..., location="path")
    try:
        index = int(index)
    except ValueError:
        current_app.logger.warning("Invalid packet index: %s", index)
        abort(400, message="Invalid packet index")

    file_path, error = _chemin_dataset(technique_id, nom)
    if error:
        return error

    try:
        packets = read_pcap(file_path)
    except Exception as e:
        current_app.logger.error("Error reading PCAP file: %s", str(e))
        abort(500, message="Error reading PCAP file")

    if index < 0 or index >= len(packets):
        current_app.logger.warning("Packet index out of range: %d (total: %d)", index, len(packets))
        abort(404, message="Packet index out of range")

    return {"payload": payload_packet(packets[index])}

