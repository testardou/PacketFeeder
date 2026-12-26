import os

from flask_smorest.fields import Upload
from marshmallow import Schema, ValidationError, fields, validate, validates

from backend.config import ALLOWED_EXTENSIONS
from backend.utils.parse_rewrite_json import parse_rewrite_json
from core.utils.rewrite_params import REWRITE_KEY_TO_PARAM


class PcapFilesSchema(Schema):
    files = fields.List(fields.String(), required=True)


class ProtocolsSchema(Schema):
    macs = fields.List(fields.String(), required=True)
    ips = fields.List(fields.String(), required=True)
    ipv6s = fields.List(fields.String(), required=True)
    tcp_ports = fields.List(fields.Int(), required=True)
    udp_ports = fields.List(fields.Int(), required=True)
    icmp_types = fields.List(fields.Int(), required=True)
    arp_ips = fields.List(fields.String(), required=True)
    dns_domains = fields.List(fields.String(), required=True)


class PcapInfoSchema(Schema):
    packet_count = fields.Int(required=True)
    total_bytes = fields.Int(required=True)
    duration_seconds = fields.Float(required=True)
    min_packet_size = fields.Int(required=True)
    max_packet_size = fields.Int(required=True)
    protocols = fields.Nested(ProtocolsSchema, required=True)


class PacketDetailsSchema(Schema):
    id = fields.Int(required=True)
    timestamp = fields.Float(required=True)
    proto = fields.Str(required=True)
    src = fields.Str(required=True)
    dst = fields.Str(required=True)

    sport = fields.Int(allow_none=True)
    dport = fields.Int(allow_none=True)

    length = fields.Int(required=True)

    has_payload = fields.Bool(required=True)
    payload_len = fields.Int(required=True)


class PacketPayloadSchema(Schema):
    payload = fields.Str(required=True)


class PcapUploadSchema(Schema):
    file = Upload(required=True)

    @validates("file")
    def verif_pcap(self, file, **kwargs):
        filename = file.filename
        if not filename:
            raise ValidationError("Empty Filename")

        ext = os.path.splitext(filename)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise ValidationError("Extension file not allowed")


class RewriteRulesField(fields.String):
    """
    Champ de formulaire qui contient une liste JSON de règles,
    par exemple '[{"old": "10.0.0.1", "new": "10.0.0.2"}]'.
    Une fois chargé, il vaut un dict {ancien: nouveau}.
    """

    def _deserialize(self, value, attr, data, **kwargs):
        texte = super()._deserialize(value, attr, data, **kwargs)
        try:
            return parse_rewrite_json(texte)
        except (ValueError, TypeError, AttributeError) as error:
            # Invalid JSON, a rule without "old"/"new", a rule that isn't an object...
            # Generic message: never the exception's details to the client
            raise ValidationError("Invalid rewrite rules") from error


class PcapRewriteSchema(Schema):
    filename = fields.String(required=True, validate=validate.Length(min=1))

    class Meta:
        # Une règle optionnelle par clé du core (ip, mac, arp-ip...).
        # include accepte les noms qui ne sont pas des noms Python valides, comme "arp-ip".
        include = {cle: RewriteRulesField() for cle in REWRITE_KEY_TO_PARAM}
