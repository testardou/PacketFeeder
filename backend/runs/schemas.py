import os

from marshmallow import (
    Schema,
    ValidationError,
    fields,
    validate,
    validates,
    validates_schema,
)

from backend.config import ALLOWED_EXTENSIONS
from backend.pcaps.schemas import RewriteRulesField
from core.utils.rewrite_params import REWRITE_KEY_TO_PARAM


class ReplayFormSchema(Schema):
    file = fields.String(required=True)
    iface = fields.String(required=True)
    sid = fields.String(required=True)
    mode = fields.String(required=True, validate=validate.OneOf(['realtime', 'faster', 'fastest']))
    index = fields.Integer(validate=validate.Range(min=0))
    range = fields.String()

    class Meta:
        # Une règle de rewrite par clé ("ip", "mac", "arp-ip"...), déjà convertie en dict par RewriteRulesField.
        # Les clés contiennent des tirets, qui ne peuvent pas être des noms d'attributs Python : d'où include
        include = {cle: RewriteRulesField() for cle in REWRITE_KEY_TO_PARAM}

    @validates('file')
    def verif_pcap(self, file, **kwargs):
        if not file:
            raise ValidationError("No filename")
        
        ext = os.path.splitext(file)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise ValidationError("Extension file not allowed")

    @validates_schema
    def index_ou_range(self, data, **kwargs):
        # Le front envoie parfois range="" quand le filtre est désactivé : on teste la valeur, pas la présence
        if data.get("index") is not None and data.get("range"):
            raise ValidationError("Use either index or range, not both", field_name="range")
