from flask_socketio import SocketIO

# Allowed origins are set in create_app() (socketio.init_app), from the app config
socketio = SocketIO()
