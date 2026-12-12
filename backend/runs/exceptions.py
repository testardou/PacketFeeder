class RunError(Exception):
    """Classe mère de toutes les erreurs métier du run."""

    code = "run_error"          # identifiant stable, pour le front et les logs
    message = "Run error"       # message par défaut, sûr à montrer au client

    def __init__(self, message=None):
        super().__init__(message or self.message)
        if message:
            self.message = message


class InvalidFilePath(RunError):
    code = "invalid_file_path"
    message = "Invalid file path"

    def __init__(self, file):
        self.file = file
        super().__init__()


class PcapNotFound(RunError):
    code = "pcap_not_found"
    message = "PCAP file not found"

    def __init__(self, file):
        self.file = file
        super().__init__()


class PcapInvalid(RunError):
    code = "pcap_invalid"
    message = "PCAP file not valid"

    def __init__(self, file):
        self.file = file
        super().__init__()


class IndexOutOfRange(RunError):
    code = "index_out_of_range"

    def __init__(self, index, total):
        self.index = index
        self.total = total
        # Seulement des nombres venus de la requête et du PCAP : rien d'interne au serveur
        super().__init__(f"Index {index} is out of range (0-{total - 1})")


class InvalidRange(RunError):
    code = "invalid_range"
    message = "Invalid range, expected start-end"

    def __init__(self, value, message=None):
        self.value = value
        super().__init__(message)
