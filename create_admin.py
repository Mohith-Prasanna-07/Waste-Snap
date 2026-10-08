
from app import app
from models import db, User
from db_helpers import get_user_by_email
from werkzeug.security import generate_password_hash
from getpass import getpass


# Create an admin account for local testing
with app.app_context():

    print("Create WASTE SNAP Admin Account")

    # Collect admin details
    name = input("Enter admin name: ").strip()
    email = input("Enter admin email: ").strip().lower()

    # getpass hides the password as you type
    password = getpass("Enter admin password: ")

    # Check that details are valid
    if not name or not email or "@" not in email:
        print("Please enter a valid name and email.")

    elif len(password) < 8:
        print("Password must have at least 8 characters.")

    elif get_user_by_email(email):
        print("An account with this email already exists.")

    else:
        # Create the admin user
        admin = User(
            name=name,
            email=email,
            password_hash=generate_password_hash(password),
            role="admin"
        )

        # Save the user in MySQL
        db.session.add(admin)
        db.session.commit()

        print("Admin account created successfully!")
