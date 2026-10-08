
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

# Database object shared across the application
db = SQLAlchemy()


# -----------------------------------------
# USERS TABLE
# -----------------------------------------

class User(UserMixin, db.Model):

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(100), nullable=False)

    email = db.Column(
        db.String(150),
        unique=True,
        nullable=False
    )

    # Store hashed passwords, not plain text
    password_hash = db.Column(
        db.String(255),
        nullable=False
    )

    # citizen, admin, worker, or company
    role = db.Column(
        db.String(20),
        nullable=False,
        default="citizen"
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.now,
        nullable=False
    )


# -----------------------------------------
# COMPLAINTS TABLE
# -----------------------------------------

class Complaint(db.Model):

    __tablename__ = "complaints"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # Citizen who submitted the complaint
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    # Complaint type: garbage or pothole
    type = db.Column(
        db.String(20),
        nullable=False
    )

    # Description of the reported issue
    description = db.Column(
        db.Text,
        nullable=False
    )

    # Location entered manually by the citizen
    location = db.Column(
        db.String(255),
        nullable=False
    )

    # Original photograph uploaded by the citizen
    # Only the filename is saved in MySQL
    image_filename = db.Column(
        db.String(255),
        nullable=True
    )

    # Complaint status:
    # Submitted -> Verified -> Assigned
    # -> In Progress -> Resolved
    status = db.Column(
        db.String(30),
        nullable=False,
        default="Submitted"
    )

    # True when the worker has completed the job
    # False when work has not been completed
    worker_done = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    # Photograph uploaded by the worker
    # showing that the issue has been fixed
    # Only the filename is saved in MySQL
    resolution_image_filename = db.Column(
        db.String(255),
        nullable=True
    )

    # Worker assigned to the complaint by admin
    # Initially NULL until someone is assigned
    assigned_worker_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True
    )

    # Date and time the complaint was submitted
    created_at = db.Column(
        db.DateTime,
        default=datetime.now,
        nullable=False
    )

    # Updated automatically when complaint changes
    updated_at = db.Column(
        db.DateTime,
        default=datetime.now,
        onupdate=datetime.now,
        nullable=False
    )


# -----------------------------------------
# PAYMENTS TABLE
# -----------------------------------------

class Payment(db.Model):

    __tablename__ = "payments"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # Company associated with the payment
    company_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    # Worker associated with the payment (optional)
    worker_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True
    )

    # Payment amount, with two decimal places
    amount = db.Column(
        db.Numeric(10, 2),
        nullable=False
    )

    # Payment status: paid or pending
    status = db.Column(
        db.String(20),
        nullable=False,
        default="pending"
    )

    # Payment reference number
    reference = db.Column(
        db.String(100),
        nullable=True
    )

    # Additional payment information
    note = db.Column(
        db.Text,
        nullable=True
    )

    # Date and time payment record was created
    created_at = db.Column(
        db.DateTime,
        default=datetime.now,
        nullable=False
    )
