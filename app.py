
import os
import bcrypt

from flask import (
    Flask,
    jsonify,
    request,
    render_template,
    redirect,
    url_for,
    flash,
    session
)

from dotenv import load_dotenv
from database import init_db, close_db, get_db
from functools import wraps

load_dotenv()
def login_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        if "user_id" not in session:
            flash("Please log in to access this page.", "error")
            return redirect(url_for("login"))

        return view(**kwargs)

    return wrapped_view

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
        return render_template("index.html")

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


    # Login
    @app.route("/login", methods=["GET", "POST"])
    def login():

        if request.method == "POST":

            email = request.form["email"].strip().lower()
            password = request.form["password"]

            db = get_db()

            with db.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, full_name, username, email, password_hash, role
                    FROM users
                    WHERE email = %s
                    """,
                    (email,)
                )

                user = cursor.fetchone()

            if user and bcrypt.checkpw(
                password.encode("utf-8"),
                user[4].encode("utf-8")
            ):

                session.clear()

                session["user_id"] = user[0]
                session["full_name"] = user[1]
                session["username"] = user[2]
                session["role"] = user[5]

                flash("Welcome back!", "success")

                return redirect(url_for("home"))

            flash("Invalid email or password.", "error")

        return render_template("auth/login.html")


    @app.route("/logout")
    def logout():
        session.clear()
        flash("You have been logged out.", "success")
        return redirect(url_for("login"))


    @app.route("/dashboard")
    @login_required
    def dashboard():
        return f"Welcome to Gagetz, {session['full_name']}!"

    @app.route("/products")
    def products():
        db = get_db()

        with db.cursor() as cursor:
            cursor.execute("""
                SELECT id, name, description, price, stock, category, image
                FROM products
                WHERE stock > 0
                ORDER BY id DESC
            """)

            products = cursor.fetchall()

        return render_template(
            "products.html",
            products=products
        )

    # Individual product details
    @app.route("/product/<int:product_id>")
    def product_detail(product_id):
        db = get_db()

        with db.cursor() as cursor:
            cursor.execute("""
                SELECT id, name, description, price, stock, category, image
                FROM products
                WHERE id = %s
            """, (product_id,))

            product = cursor.fetchone()

        if product is None:
            flash("Product not found.", "error")
            return redirect(url_for("products"))

        return render_template(
            "product_detail.html",
            product=product
        )


    # Add product to cart
    @app.route("/cart/add/<int:product_id>", methods=["POST"])
    @login_required
    def add_to_cart(product_id):
        db = get_db()

        with db.cursor() as cursor:
            cursor.execute(
                "SELECT id, stock FROM products WHERE id = %s",
                (product_id,)
            )
            product = cursor.fetchone()

            if product is None:
                flash("Product not found.", "error")
                return redirect(url_for("products"))

            if product[1] < 1:
                flash("This product is out of stock.", "error")
                return redirect(url_for("products"))

            cursor.execute(
                """
                INSERT INTO cart (user_id, product_id, quantity)
                VALUES (%s, %s, 1)
                ON CONFLICT (user_id, product_id)
                DO UPDATE SET quantity = cart.quantity + 1
                WHERE cart.quantity < %s
                """,
                (session["user_id"], product_id, product[1])
            )

        db.commit()
        flash("Product added to your cart!", "success")
        return redirect(url_for("products"))


    # Shopping cart
    @app.route("/cart")
    @login_required
    def cart():
        db = get_db()

        with db.cursor() as cursor:
            cursor.execute("""
                SELECT
                    cart.id,
                    products.name,
                    products.price,
                    cart.quantity,
                    (products.price * cart.quantity) AS subtotal
                FROM cart
                JOIN products ON cart.product_id = products.id
                WHERE cart.user_id = %s
                ORDER BY cart.id DESC
            """, (session["user_id"],))

            cart_items = cursor.fetchall()

        total = sum(item[4] for item in cart_items)

        return render_template(
            "cart.html",
            cart_items=cart_items,
            total=total
        )

    return app



app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
