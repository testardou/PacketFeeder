import os

from flask import current_app
from flask_smorest import Blueprint, abort

from backend.extension import socketio
from backend.replay.replay_loop import replay_loop_common
from backend.runs.schemas import ReplayFormSchema
from backend.sockets.realtime import running_status, should_run
from backend.utils.validate_file_path import validate_file_path_auto
from core.pcap.read_pcap import read_pcap
from core.pcap.rewrite_packets import rewrite_packets
from core.utils.rewrite_params import REWRITE_KEY_TO_PARAM, build_rewrite_kwargs

runs_bp = Blueprint('replay', __name__, url_prefix='/api')

@runs_bp.route('/replay', methods=["POST"])
@runs_bp.arguments(ReplayFormSchema, location='form')
def replay(form):
    file = form['file']
    iface = form['iface']
    sid = form['sid']
    index = form.get('index')
    range = form.get('range')
    
    
    current_app.logger.info("Request received: file=%s, iface=%s", file, iface)

    file_path, error = validate_file_path_auto(file)
    if error:
        abort(400, message='File path error')

    # Les règles absentes du formulaire ne sont pas dans le dict ; les présentes sont déjà des dicts
    rewrites = {}
    for key in REWRITE_KEY_TO_PARAM:
        if key in form:
            rewrites[key] = form[key]

    rewrite_kwargs = build_rewrite_kwargs(rewrites)

    # validate_file_path_auto vérifie le chemin, pas l'existence du fichier (sauf pour les datasets)
    if not os.path.isfile(file_path):
        current_app.logger.warning("PCAP file not found: %s", file_path)
        abort(404, message="PCAP file not found")

    try:
        packets = read_pcap(file_path)
    except Exception as e:
        current_app.logger.error("Error reading PCAP file: %s", str(e))
        abort(400, message="Error reading PCAP file")
    total_packets = len(packets)
    
    if index is not None:
        if index >= total_packets:
            abort(400, message=f"Index {index} is out of range (0-{total_packets-1})")
        packets = [packets[index]]
        current_app.logger.info(f"Filtering: replaying only packet at index {index}")
    elif range:
        # "5" (sans tiret) ou "a-b" lèvent ValueError : sans ce try, c'est une 500
        try:
            start_str, end_str = range.split("-", 1)
            start = int(start_str.strip())
            end = int(end_str.strip())
        except ValueError:
            current_app.logger.warning("Invalid range: %r", range)
            abort(400, message="Invalid range, expected start-end")

        if start < 0 or end >= total_packets:
            abort(400, message=f"Range {start}-{end} is out of bounds (0-{total_packets-1})")
        if start > end:
            abort(400, message=f"Start index {start} must be <= end index {end}")
        
        packets = packets[start:end+1]
        current_app.logger.info(f"Filtering: replaying packets from index {start} to {end} ({len(packets)} packets)")
  

    
    packets = rewrite_packets(
        packets,
        **rewrite_kwargs
    )
    should_run[sid] = True
    running_status[sid] = True  # Track that replay is running
    current_app.logger.info("Should run: %s", should_run)
    socketio.emit("run_status", {"sid": sid, "running": True}, room=sid, namespace="/realtime")

    # Lance la boucle d'envoi en tâche de fond : la requête HTTP répond tout de suite
    socketio.start_background_task(
        replay_loop_common, packets, iface, sid, mode=form["mode"], emit_progress=True
    )
    current_app.logger.info("Replay started: %d packets on %s (mode=%s)", len(packets), iface, form["mode"])
    return {"message": "Replay started", "packet_count": len(packets), "mode": form["mode"]}
