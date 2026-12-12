from flask import current_app
from flask_smorest import Blueprint, abort
from backend.interfaces.schemas import GetInterfacesSchema
from core.utils.get_ifaces import get_ifaces

interfaces_bp = Blueprint("interfaces", __name__, url_prefix="/api")

@interfaces_bp.route("/get-interfaces/", methods=["GET"])
@interfaces_bp.response(200, GetInterfacesSchema)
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
