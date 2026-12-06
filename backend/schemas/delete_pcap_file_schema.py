from marshmallow import Schema, fields

class DeletePcapFileSchema(Schema):
    message = fields.String(required=True)
    filename = fields.String(required=True)