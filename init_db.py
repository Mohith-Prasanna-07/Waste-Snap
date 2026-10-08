
# Import our Flask application
from app import app

# Import models so SQLAlchemy knows the tables
from models import db, User, Complaint, Payment


# Connect to the Flask application
with app.app_context():

    # Create tables that do not already exist
    db.create_all()

    print("WASTE SNAP database tables created!")
