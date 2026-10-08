
from werkzeug.security import generate_password_hash

from models import db, User

from models import Complaint


# Find a user using their email address
def get_user_by_email(email):

    return db.session.execute(
        db.select(User).filter_by(email=email)
    ).scalar_one_or_none()


# Create a new citizen account
def create_citizen(name, email, password):

    # Convert the password into a secure hash
    hashed_password = generate_password_hash(password)

    # Create a user object
    new_user = User(
        name=name,
        email=email,
        password_hash=hashed_password,
        role="citizen"
    )

    # Save the new user to MySQL
    db.session.add(new_user)
    db.session.commit()

    return new_user



# Find a user using their ID
def get_user_by_id(user_id):

    # Make sure the ID is valid
    if not str(user_id).isdigit():
        return None

    # Retrieve the user from MySQL
    return db.session.get(User, int(user_id))

# Save a new citizen complaint to MySQL
def create_complaint(user_id, issue_type, description,
                     location, image_filename):

    new_complaint = Complaint(
        user_id=user_id,
        type=issue_type,
        description=description,
        location=location,
        image_filename=image_filename,
        status="Submitted"
    )

    # Save the complaint in MySQL
    db.session.add(new_complaint)
    db.session.commit()

    return new_complaint



# -----------------------------------------
# GET COMPLAINTS SUBMITTED BY A CITIZEN
# -----------------------------------------

def get_complaints_by_user(user_id):

    # Find complaints belonging to the given user
    # Show newest complaints first
    complaints = db.session.execute(
        db.select(Complaint)
        .filter_by(user_id=user_id)
        .order_by(Complaint.created_at.desc())
    ).scalars().all()

    return complaints



# -----------------------------------------
# GET ALL COMPLAINTS FOR ADMIN
# -----------------------------------------

def get_all_complaints():

    # Get every complaint along with the citizen
    # who submitted it
    records = db.session.execute(
        db.select(Complaint, User)
        .join(User, Complaint.user_id == User.id)
        .order_by(Complaint.created_at.desc())
    ).all()

    return records



# -----------------------------------------
# VERIFY A COMPLAINT
# -----------------------------------------

def verify_complaint(complaint_id):

    # Find the complaint using its ID
    complaint = db.session.get(
        Complaint, complaint_id
    )

    # Return False if the complaint doesn't exist
    if complaint is None:
        return False

    # Only submitted complaints can be verified
    if complaint.status != "Submitted":
        return False

    # Update the complaint status
    complaint.status = "Verified"

    # Save the change in MySQL
    db.session.commit()

    return True



# -----------------------------------------
# GET ALL WORKERS
# -----------------------------------------

def get_workers():

    # Retrieve users whose role is worker
    workers = db.session.execute(
        db.select(User)
        .filter_by(role="worker")
        .order_by(User.name.asc())
    ).scalars().all()

    return workers


# -----------------------------------------
# ASSIGN COMPLAINT TO WORKER
# -----------------------------------------

def assign_complaint(complaint_id, worker_id):

    # Find the complaint
    complaint = db.session.get(
        Complaint, complaint_id
    )

    # Check whether the complaint exists
    if complaint is None:
        return False

    # Only verified complaints can be assigned
    if complaint.status != "Verified":
        return False

    # Check whether a worker was selected
    if worker_id is None:
        return False

    # Find the selected worker
    worker = db.session.get(User, worker_id)

    # Ensure the selected user is actually a worker
    if worker is None or worker.role != "worker":
        return False

    # Assign the complaint
    complaint.assigned_worker_id = worker.id

    # Update complaint status
    complaint.status = "Assigned"

    # Save changes in MySQL
    db.session.commit()

    return True



# -----------------------------------------
# GET COMPLAINTS ASSIGNED TO A WORKER
# -----------------------------------------

def get_worker_complaints(worker_id):

    # Retrieve complaints assigned to this worker
    complaints = db.session.execute(
        db.select(Complaint)
        .filter_by(assigned_worker_id=worker_id)
        .order_by(Complaint.created_at.desc())
    ).scalars().all()

    return complaints


# -----------------------------------------
# WORKER STARTS WORK ON A COMPLAINT
# -----------------------------------------

def start_work_on_complaint(complaint_id, worker_id):

    # Find the complaint using its ID
    complaint = db.session.get(
        Complaint, complaint_id
    )

    # Check whether the complaint exists
    if complaint is None:
        return False

    # Ensure the complaint belongs to this worker
    if complaint.assigned_worker_id != worker_id:
        return False

    # Only assigned complaints can be started
    if complaint.status != "Assigned":
        return False

    # Update complaint status
    complaint.status = "In Progress"

    # Save changes in MySQL
    db.session.commit()

    return True



# -----------------------------------------
# WORKER MARKS COMPLAINT AS DONE
# -----------------------------------------

def mark_work_done(complaint_id, worker_id, photo_filename):

    # Find the complaint
    complaint = db.session.get(
        Complaint, complaint_id
    )

    # Check that the complaint exists
    if complaint is None:
        return False

    # Make sure the complaint belongs to this worker
    if complaint.assigned_worker_id != worker_id:
        return False

    # Worker must have started the job
    if complaint.status != "In Progress":
        return False

    # Prevent duplicate completion
    if complaint.worker_done:
        return False

    # Photograph must be provided
    if not photo_filename:
        return False

    # Save the completion photograph filename
    complaint.resolution_image_filename = photo_filename

    # Mark work as completed
    complaint.worker_done = True

    # Save both changes in MySQL
    db.session.commit()

    return True



# -----------------------------------------
# ADMIN RESOLVES A COMPLETED COMPLAINT
# -----------------------------------------

def resolve_complaint(complaint_id):

    # Find the complaint in MySQL
    complaint = db.session.get(Complaint, complaint_id)

    # Check that the complaint exists
    if complaint is None:
        return False

    # Complaint must be In Progress
    if complaint.status != "In Progress":
        return False

    # Worker must have finished the job
    if not complaint.worker_done:
        return False

    # Worker must have uploaded completion evidence
    if not complaint.resolution_image_filename:
        return False

    # Admin officially resolves the complaint
    complaint.status = "Resolved"

    # Save the updated status to MySQL
    db.session.commit()

    return True



# -----------------------------------------
# GET RESOLVED COMPLAINTS FOR A CITIZEN
# -----------------------------------------

def get_resolved_complaints_by_user(user_id):

    # Find resolved complaints belonging to this citizen
    # Show the five most recently updated complaints
    complaints = db.session.execute(
        db.select(Complaint)
        .filter_by(
            user_id=user_id,
            status="Resolved"
        )
        .order_by(Complaint.updated_at.desc())
        .limit(5)
    ).scalars().all()

    return complaints
