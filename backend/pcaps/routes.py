import os
from os import listdir
from os.path import isfile, join

from flask import current_app, request, jsonify
from flask_smorest import Blueprint, abort
from scapy.utils import PcapWriter
from werkzeug.utils import secure_filename

from backend.config import ALLOWED_EXTENSIONS, UPLOAD_FOLDER
from backend.pcaps.schemas import (
    PacketDetailsSchema,
    PacketPayloadSchema,
    PcapFilesSchema,
    PcapInfoSchema,
)
from backend.utils.parse_rewrite_json import parse_rewrite_json
from backend.utils.validate_file_path import (
    ensure_upload_folder_exists,
    validate_file_path,
)
from core.pcap.parse_packet import parse_packet
from core.pcap.payload_packet import payload_packet
from core.pcap.pcap_infos import pcap_infos
from core.pcap.read_pcap import read_pcap
from core.pcap.rewrite_packets import rewrite_packets
from core.utils.rewrite_params import REWRITE_KEY_TO_PARAM, build_rewrite_kwargs


pcaps_bp = Blueprint("pcaps", __name__, url_prefix="/api")

ensure_upload_folder_exists()


@pcaps_bp.route("/pcaps", methods=["GET"])
@pcaps_bp.response(200, PcapFilesSchema)
def get_pcap_files():
    """
    Get list of all PCAP files available on the server.

    Returns:
        JSON response with list of PCAP filenames

    Raises:
        500: If error reading directory
    """
    current_app.logger.info("Get PCAP files request received")

    try:
        pcap_files = [
            f for f in listdir(UPLOAD_FOLDER)
            if isfile(join(UPLOAD_FOLDER, f))
            and any(f.lower().endswith(ext) for ext in ALLOWED_EXTENSIONS)
        ]
        current_app.logger.info("Found %d PCAP files", len(pcap_files))
        return {"files": pcap_files}
    except Exception as e:
        current_app.logger.error("Error listing PCAP files: %s", str(e))
        abort(500, message="Error listing PCAP files")


@pcaps_bp.route("/pcaps", methods=["POST"])
def upload_pcap_file():
    """
    Upload a PCAP file to the server.

    Args:
        file: PCAP file to upload (multipart/form-data)

    Returns:
        201 with upload status and filename

    Raises:
        400: If file is missing, empty, or invalid type
        409: If file already exists
        500: If upload fails
    """
    current_app.logger.info("Upload request received")

    if "file" not in request.files:
        current_app.logger.warning("No file in request")
        return jsonify({"error": "Missing file"}), 400

    file = request.files["file"]

    if file.filename == "":
        current_app.logger.warning("Empty filename in upload request")
        return jsonify({"error": "Empty filename"}), 400

    original_name = secure_filename(file.filename)

    ext = os.path.splitext(original_name)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        current_app.logger.warning("Invalid file type: %s", ext)
        return jsonify({"error": "Invalid file type"}), 400

    file_path = os.path.realpath(os.path.join(UPLOAD_FOLDER, original_name))

    if os.path.isfile(file_path):
        current_app.logger.warning("File already exists: %s", file_path)
        return jsonify({"error": "File already exists"}), 409

    try:
        file.save(file_path)
        current_app.logger.info("File uploaded successfully: %s", file_path)
        return jsonify({
            "message": "File uploaded successfully",
            "filename": original_name
        }), 201
    except Exception as e:
        current_app.logger.error("Error saving file: %s", str(e))
        return jsonify({"error": "Error saving file"}), 500


@pcaps_bp.route("/pcaps/<nom>", methods=["DELETE"])
@pcaps_bp.response(204)
def delete_pcap_file(nom):
    """
    Delete a PCAP file from the server.

    Args:
        nom: Name of the file to delete (path)

    Returns:
        204, no content

    Raises:
        400: If file is invalid
        404: If file not found
        403: If permission denied
        500: If deletion fails
    """
    current_app.logger.info("Delete request received: %s", nom)

    # Validate file path securely
    file_path, error = validate_file_path(nom)
    if error:
        return error

    if not os.path.isfile(file_path):
        current_app.logger.warning("File not found: %s", file_path)
        abort(404)

    try:
        os.remove(file_path)
        current_app.logger.info("File deleted successfully: %s", file_path)
        return None
    except PermissionError:
        current_app.logger.error("Permission denied deleting file: %s", file_path)
        abort(403)
    except Exception as e:
        current_app.logger.error("Unexpected error deleting file %s: %s", file_path, str(e))
        abort(500)


@pcaps_bp.route("/pcaps/<nom>", methods=["GET"])
@pcaps_bp.response(200, PcapInfoSchema)
def infos_pcap(nom):
    """
    Get general information about an uploaded PCAP file.

    Args:
        nom: Name of the PCAP file (path)

    Returns:
        JSON response with PCAP information

    Raises:
        400: If file is invalid
        404: If file not found
        500: If error reading PCAP
    """
    current_app.logger.info("Infos request received: %s", nom)

    # Validate file path securely (UPLOAD_FOLDER only, datasets have their own routes in mitre/)
    file_path, error = validate_file_path(nom)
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

    infos = pcap_infos(packets)
    return infos


@pcaps_bp.route("/pcaps/<nom>/packets", methods=["GET"])
@pcaps_bp.response(200, PacketDetailsSchema(many=True))
def details_packets_pcap(nom):
    """
    Get detailed information about all packets in an uploaded PCAP file.

    Args:
        nom: Name of the PCAP file (path)

    Returns:
        JSON response with list of packet details

    Raises:
        400: If file is invalid
        404: If file not found
        500: If error reading PCAP
    """
    current_app.logger.info("Packets request received: %s", nom)

    # Validate file path securely (UPLOAD_FOLDER only, datasets have their own routes in mitre/)
    file_path, error = validate_file_path(nom)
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


@pcaps_bp.route("/pcaps/<nom>/packets/<index>/payload", methods=["GET"])
@pcaps_bp.response(200, PacketPayloadSchema)
def packet_payload(nom, index):
    """
    Get the payload of a specific packet from an uploaded PCAP file.

    Args:
        nom: Name of the PCAP file (path)
        index: Packet index (0-based, path)

    Returns:
        JSON response with packet payload in hex format

    Raises:
        400: If file or index is invalid
        404: If file not found or packet index out of range
    """
    current_app.logger.info("Payload request received: %s, packet %s", nom, index)

    # TODO: remplacé par le schéma @bp.arguments(..., location="path")
    try:
        index = int(index)
    except ValueError:
        current_app.logger.warning("Invalid packet index: %s", index)
        abort(400, message="Invalid packet index")

    # Validate file path securely (UPLOAD_FOLDER only, datasets have their own routes in mitre/)
    file_path, error = validate_file_path(nom)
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

    pkt = packets[index]
    hex_payload = payload_packet(pkt)

    return {"payload": hex_payload}


@pcaps_bp.route("/pcaps/<nom>/rewrites", methods=["POST"])
def rewrite_pcap_file(nom):
    """
    Rewrite an uploaded PCAP file with modified network fields, into a new file.

    Args:
        nom: Name of the source PCAP file (path)
        filename: Name for the new rewritten PCAP file (form data)
        ip, mac, ipv6, etc.: JSON strings with rewrite mappings (form data)

    Returns:
        201 with rewrite status and the new filename

    Raises:
        400: If parameters are missing or invalid
        404: If source file not found
        500: If rewrite fails
    """
    current_app.logger.info("Rewrite request received: %s", nom)

    filename = request.form.get('filename', "")

    if not filename or filename == "":
        current_app.logger.warning("Empty filename parameter")
        return jsonify({"error": "Empty filename"}), 400

    rewrites = {}
    for key in REWRITE_KEY_TO_PARAM:
        raw = request.form.get(key, "")
        if raw:
            rewrites[key] = parse_rewrite_json(raw)

    rewrite_kwargs = build_rewrite_kwargs(rewrites)

    # Validate source file path securely
    file_path, error = validate_file_path(nom)
    if error:
        return error

    if not os.path.isfile(file_path):
        current_app.logger.warning("Source file not found: %s", file_path)
        return jsonify({"error": "Source file not found"}), 404

    try:
        packets = read_pcap(file_path)
    except Exception as e:
        current_app.logger.error("Error reading PCAP file: %s", str(e))
        return jsonify({"error": "Error reading PCAP file"}), 500
    packets = rewrite_packets(
        packets,
        **rewrite_kwargs
    )

    # Secure the output filename
    secure_output_name = secure_filename(filename)
    if not secure_output_name.lower().endswith(".pcap"):
        secure_output_name += ".pcap"

    save_path = os.path.join(UPLOAD_FOLDER, secure_output_name)

    try:
        writer = PcapWriter(
            save_path,
            append=False,
            sync=False,
            bufsz=8192
        )
        writer.write(packets)
        writer.close()

        current_app.logger.info("File rewritten successfully: %s", save_path)
        return jsonify({
            "message": "File modified and uploaded",
            "filename": secure_output_name
        }), 201
    except Exception as e:
        current_app.logger.error("Error writing rewritten PCAP: %s", str(e))
        return jsonify({"error": "Error writing rewritten PCAP file"}), 500
