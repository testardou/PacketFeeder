from backend.app import create_app

# Development server. In Docker, gunicorn builds the app itself: backend.app:create_app()
create_app().run(host="127.0.0.1", port=5000)
