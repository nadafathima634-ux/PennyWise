
import os
from dotenv import load_dotenv
from flask import Flask, render_template
from flask_wtf.csrf import CSRFProtect

from database import get_db_connection
from routes.auth import auth_bp
from routes.dashboard import dashboard_bp
from routes.transactions import transactions_bp
from routes.planning import planning_bp

load_dotenv()

app = Flask(__name__)

secret_key = os.getenv("SECRET_KEY")

if not secret_key:
    raise RuntimeError("SECRET_KEY is missing from the .env file.")

app.config["SECRET_KEY"] = secret_key
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

csrf = CSRFProtect(app)

app.register_blueprint(auth_bp)
app.register_blueprint(dashboard_bp)
app.register_blueprint(transactions_bp)
app.register_blueprint(planning_bp)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/health")
def health():
    connection = get_db_connection()
    try:
        connection.execute("SELECT 1")
    finally:
        connection.close()

    return {
        "status": "success",
        "database": "connected"
    }


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG") == "1")
