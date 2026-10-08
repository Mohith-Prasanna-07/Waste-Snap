
from flask import Flask, render_template, abort, redirect, url_for
from flask_login import (
    LoginManager,
    login_required,
    current_user
)
from sqlalchemy import text

# Import database configuration and models
from config import Config
from models import db

# Import database helper
from db_helpers import (
    get_user_by_id,
    get_resolved_complaints_by_user
)

# Import our route Blueprints
from routes.auth import auth_bp
from routes.complaints import complaints_bp

from routes.admin import admin_bp
from routes.workers import workers_bp

# -----------------------------------------
# 1. CREATE FLASK APPLICATION
# -----------------------------------------

app = Flask(__name__)

# Load configuration from config.py
app.config.from_object(Config)

# Limit image uploads to 5 MB
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024


# -----------------------------------------
# 2. CONNECT MYSQL DATABASE
# -----------------------------------------

db.init_app(app)


# -----------------------------------------
# 3. CONFIGURE FLASK-LOGIN
# -----------------------------------------

login_manager = LoginManager()

login_manager.init_app(app)

# Redirect users to login if not authenticated
login_manager.login_view = "auth.login"


# Load logged-in user from MySQL
@login_manager.user_loader
def load_user(user_id):
    return get_user_by_id(user_id)


# -----------------------------------------
# 4. REGISTER BLUEPRINTS
# -----------------------------------------

# Registration, login and logout
app.register_blueprint(auth_bp)

# Complaint reporting
app.register_blueprint(complaints_bp)

# Register Admin routes
app.register_blueprint(admin_bp)

# Register Worker routes
app.register_blueprint(workers_bp)


# -----------------------------------------
# 5. HOME PAGE
# -----------------------------------------

@app.route("/")
def home():
    return """
    <h1>Welcome to WASTE SNAP!</h1>
    <a href="/register">Register</a>
    <a href="/login">Login</a>
    """




# -----------------------------------------
# ROLE-BASED DASHBOARD REDIRECT
# -----------------------------------------

@app.route("/dashboard/<role>")
@login_required
def dashboard(role):

    # Prevent access to another role's dashboard
    if role != current_user.role:
        abort(403)

    # Redirect admin
    if role == "admin":
        return redirect(url_for("admin.dashboard"))

    # Redirect worker
    if role == "worker":
        return redirect(url_for("workers.dashboard"))

    # Citizen dashboard
    if role == "citizen":

        # Get this citizen's resolved complaints
        resolved_complaints = get_resolved_complaints_by_user(
            current_user.id
        )

        return render_template(
            "dashboard.html",
            resolved_complaints=resolved_complaints
        )

    # Company dashboard is still temporary
    return render_template("dashboard.html")



# -----------------------------------------
# 7. TEST MYSQL CONNECTION
# -----------------------------------------

@app.route("/db-check")
def check_database():

    try:
        with db.engine.connect() as connection:
            result = connection.execute(
                text("SELECT DATABASE()")
            ).scalar()

        return f"Successfully connected to MySQL: {result}"

    except Exception as error:
        app.logger.error("Database error: %s", error)
        return "Database connection failed.", 500


# -----------------------------------------
# 8. RUN FLASK APPLICATION
# -----------------------------------------

if __name__ == "__main__":
    app.run(debug=True)
