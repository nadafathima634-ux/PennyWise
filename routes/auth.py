
from functools import wraps
import sqlite3

from flask import (
    Blueprint, render_template, request,
    redirect, url_for, session
)
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)
from database import get_db_connection

auth_bp = Blueprint("auth", __name__)


# Protect pages that require login
def login_required(function):
    @wraps(function)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("auth.login"))
        return function(*args, **kwargs)

    return decorated_function


# Registration
@auth_bp.route("/register", methods=["GET", "POST"])
def register():

    message = ""

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not name or not email or not password:
            message = "Please fill in all required fields."

        elif password != confirm_password:
            message = "Passwords do not match."

        elif len(password) < 8:
            message = "Password must contain at least 8 characters."

        else:
            password_hash = generate_password_hash(password)

            connection = get_db_connection()

            try:
                connection.execute(
                    """
                    INSERT INTO users (name, email, password_hash)
                    VALUES (?, ?, ?)
                    """,
                    (name, email, password_hash)
                )

                connection.commit()
                connection.close()

                return redirect(url_for("auth.login"))

            except sqlite3.IntegrityError:
                connection.close()
                message = "An account with this email already exists."

    return render_template("register.html", message=message)


# Login
@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    message = ""

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        connection = get_db_connection()

        user = connection.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        connection.close()

        if user and check_password_hash(user["password_hash"], password):

            session.clear()
            session["user_id"] = user["user_id"]
            session["user_name"] = user["name"]

            return redirect(url_for("dashboard.dashboard"))

        message = "Invalid email or password."

    return render_template("login.html", message=message)


# Logout
@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():

    session.clear()

    return redirect(url_for("auth.login"))