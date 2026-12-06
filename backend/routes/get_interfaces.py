from flask import current_app
from flask_smorest import Blueprint, abort
from backend.schemas.get_interfaces import GetInterfacesSchema
from core.utils.get_ifaces import get_ifaces

get_interfaces_bp = Blueprint("get_interfaces", __name__, url_prefix="/api")

@get_interfaces_bp.route("/get_interfaces/", methods=["GET"])
@get_interfaces_bp.response(200, GetInterfacesSchema)
def get_interfaces():
    """
    Get list of available network interfaces.
    
    Returns:
        JSON response with list of interface names
    
    Raises:
        500: If error getting interfaces
    """
    current_app.logger.info("Get interfaces request received")
    
    try:
        interfaces = get_ifaces()
        current_app.logger.info("Found %d network interfaces", len(interfaces))
        return {"interfaces": interfaces}
    except Exception as e:
        current_app.logger.error("Error getting interfaces: %s", str(e))
        abort(500, message="Error getting network interfaces")
