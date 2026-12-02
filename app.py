
import os
from flask import Flask, jsonify
from dotenv import load_dotenv

from database import init_db, close_db

load_dotenv()


def create_app():
    app = Flask(__name__)

    # Application configuration
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")
    app.config["DATABASE_URL"] = os.getenv("DATABASE_URL")

    if not app.config["SECRET_KEY"]:
        raise RuntimeError("SECRET_KEY is not configured")

    if not app.config["DATABASE_URL"]:
        raise RuntimeError("DATABASE_URL is not configured")

    # Register database cleanup
    app.teardown_appcontext(close_db)

    # Initialize database tables
    with app.app_context():
        init_db()

    # Homepage
    @app.route("/")
    def home():
        return jsonify({
            "message": "Welcome to Gagetz!",
            "status": "running"
        })

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
