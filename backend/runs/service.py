"""
Service des runs : prépare les paquets d'un PCAP et lance leur replay.

Il ne connaît pas HTTP : pas d'abort, pas de code de statut, pas de formulaire.
Il reçoit des paramètres explicites et lève des exceptions métier (backend/runs/exceptions.py),
que la route traduit en réponses HTTP.
"""

import logging
import os

from backend.extension import socketio
from backend.replay.replay_loop import replay_loop_common
from backend.runs.exceptions import (
    IndexOutOfRange,
    InvalidFilePath,
    InvalidRange,
    PcapInvalid,
    PcapNotFound,
)
from backend.sockets.realtime import running_status, should_run
from backend.utils.validate_file_path import validate_file_path_auto
from core.pcap.read_pcap import read_pcap
from core.pcap.rewrite_packets import rewrite_packets
from core.utils.rewrite_params import build_rewrite_kwargs

# Logger du module (et pas current_app.logger) : utilisable aussi hors requête, par un worker
logger = logging.getLogger(__name__)


class RunsService:
    """
    Sans état : aucune donnée de run n'est gardée sur l'objet, une seule instance
    peut donc servir toutes les requêtes, même en parallèle.
    """

    def start_run(self, file, iface, sid, mode, index=None, range_=None, rewrites=None):
        """
        Prépare les paquets et lance le replay en tâche de fond.

        Args:
            file: nom d'un PCAP uploadé, ou chemin d'un dataset MITRE ("pcaps/techniques/...")
            iface: interface réseau d'envoi
            sid: session Socket.IO du navigateur, qui reçoit la progression
            mode: "realtime", "faster" ou "fastest"
            index: ne rejouer que ce paquet (0-based)
            range_: ne rejouer que cette plage, au format "start-end"
            rewrites: règles déjà validées, ex. {"ip": {"10.0.0.1": "10.0.0.2"}}

        Returns:
            dict: {"packet_count": ..., "mode": ...}

        Raises:
            InvalidFilePath, PcapNotFound, PcapInvalid, IndexOutOfRange, InvalidRange
        """
        logger.info("Run requested: file=%s, iface=%s, mode=%s", file, iface, mode)

        file_path = self._resolve_pcap(file)
        # Converties avant la lecture du PCAP, qui peut être gros
        rewrite_kwargs = build_rewrite_kwargs(rewrites or {})

        packets = self._read_pcap(file, file_path)
        packets = self._filter_packets(packets, index, range_)
        packets = rewrite_packets(packets, **rewrite_kwargs)

        self._launch(packets, iface, sid, mode)
        return {"packet_count": len(packets), "mode": mode}

    def _resolve_pcap(self, file):
        """Chemin absolu du PCAP, après les vérifications de sécurité et d'existence."""
        file_path, error = validate_file_path_auto(file)
        if error:
            raise InvalidFilePath(file)
        # validate_file_path_auto vérifie le chemin, pas l'existence du fichier (sauf pour les datasets)
        if not os.path.isfile(file_path):
            raise PcapNotFound(file)
        return file_path

    def _read_pcap(self, file, file_path):
        try:
            return read_pcap(file_path)
        except Exception as e:
            # Le détail (message Scapy, chemin) part dans les logs, jamais au client
            logger.error("Error reading PCAP file %s: %s", file_path, e)
            raise PcapInvalid(file) from e

    def _filter_packets(self, packets, index, range_):
        """Un seul paquet (index), une plage (range_), ou tout le PCAP."""
        total = len(packets)

        # "is not None" : l'index 0 est une valeur légitime
        if index is not None:
            if index >= total:
                raise IndexOutOfRange(index, total)
            logger.info("Filtering: replaying only packet at index %d", index)
            return [packets[index]]

        # Test de vérité : "" (envoyé par le front quand le filtre est désactivé) veut dire "pas de plage"
        if range_:
            start, end = self._parse_range(range_)
            if start < 0 or end >= total:
                raise InvalidRange(range_, f"Range {start}-{end} is out of bounds (0-{total - 1})")
            if start > end:
                raise InvalidRange(range_, f"Start index {start} must be <= end index {end}")
            logger.info(
                "Filtering: replaying packets %d to %d (%d packets)", start, end, end - start + 1
            )
            return packets[start : end + 1]

        return packets

    def _parse_range(self, range_):
        """ "3-10" -> (3, 10). "5" (sans tiret) ou "a-b" -> InvalidRange."""
        try:
            start_str, end_str = range_.split("-", 1)
            return int(start_str.strip()), int(end_str.strip())
        except ValueError:
            raise InvalidRange(range_) from None

    def _launch(self, packets, iface, sid, mode):
        """Lance la boucle d'envoi en tâche de fond : l'appelant n'attend pas la fin du replay."""
        should_run[sid] = True
        running_status[sid] = True
        socketio.emit("run_status", {"sid": sid, "running": True}, room=sid, namespace="/realtime")
        socketio.start_background_task(
            replay_loop_common, packets, iface, sid, mode=mode, emit_progress=True
        )
        logger.info("Replay started: %d packets on %s (mode=%s)", len(packets), iface, mode)
