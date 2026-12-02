
import os
import bcrypt

from flask import (
    Flask,
    jsonify,
    request,
    render_template,
    redirect,
    url_for,
    flash
)

from dotenv import load_dotenv
from database import init_db, close_db, get_db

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

    # Registration
    @app.route("/register", methods=["GET", "POST"])
    def register():

        if request.method == "POST":

            full_name = request.form["full_name"].strip()
            username = request.form["username"].strip()
            email = request.form["email"].strip().lower()
            password = request.form["password"]

            # Hash the password
            password_hash = bcrypt.hashpw(
                password.encode("utf-8"),
                bcrypt.gensalt()
            ).decode("utf-8")

            db = get_db()

            try:
                with db.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO users
                        (full_name, username, email, password_hash)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (full_name, username, email, password_hash)
                    )

                db.commit()

                flash(
                    "Account created successfully! Please log in.",
                    "success"
                )

                return redirect(url_for("login"))

            except Exception:
                db.rollback()
                flash(
                    "Username or email may already exist.",
                    "error"
                )

        return render_template("auth/register.html")


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
