from marshmallow import Schema, fields


class PcapFilesSchema(Schema):
    files = fields.List(fields.String(), required=True)


class DeletePcapFileSchema(Schema):
    message = fields.String(required=True)
    filename = fields.String(required=True)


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
