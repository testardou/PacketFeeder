from marshmallow import Schema, fields


class InterfacesSchema(Schema):
    interfaces = fields.List(fields.String(), required=True)
