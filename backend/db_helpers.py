
import secrets
from datetime import datetime
from decimal import Decimal, InvalidOperation

from pymongo.errors import DuplicateKeyError
from werkzeug.security import generate_password_hash

from models import User, get_db, to_object_id


# -----------------------------------------
# SMALL CONVERTERS
# -----------------------------------------

# Turn a MongoDB complaint document into a dictionary
# that the HTML templates can use (complaint.id, complaint.status ...)
def complaint_to_dict(document):

    complaint = dict(document)

    complaint["id"] = str(complaint.pop("_id"))

    return complaint


# Find a user using their email address
def get_user_by_email(email):

    document = get_db().users.find_one({"email": email})

    return User(document) if document else None


# Create an account with the given role
def create_user(name, email, password, role):

    document = {
        "name": name,
        "email": email,
        "password_hash": generate_password_hash(password),
        "role": role,
        "created_at": datetime.now()
    }

    result = get_db().users.insert_one(document)

    document["_id"] = result.inserted_id

    return User(document)


# Create a new citizen account
def create_citizen(name, email, password):

    return create_user(name, email, password, "citizen")


# Find a user using their ID
def get_user_by_id(user_id):

    # Make sure the ID is valid
    object_id = to_object_id(user_id)

    if object_id is None:
        return None

    document = get_db().users.find_one({"_id": object_id})

    return User(document) if document else None


# Save a new citizen complaint
def create_complaint(user_id, issue_type, description,
                     location, image_filename):

    now = datetime.now()

    document = {
        "user_id": to_object_id(user_id),
        "type": issue_type,
        "description": description,
        "location": location,
        "image_filename": image_filename,
        "status": "Submitted",
        "worker_done": False,
        "resolution_image_filename": None,
        "assigned_worker_id": None,
        "created_at": now,
        "updated_at": now
    }

    result = get_db().complaints.insert_one(document)

    document["_id"] = result.inserted_id

    return complaint_to_dict(document)


# -----------------------------------------
# GET COMPLAINTS SUBMITTED BY A CITIZEN
# -----------------------------------------

def get_complaints_by_user(user_id):

    # Show newest complaints first
    records = get_db().complaints.find(
        {"user_id": to_object_id(user_id)}
    ).sort("created_at", -1)

    return [complaint_to_dict(record) for record in records]


# -----------------------------------------
# GET ALL COMPLAINTS FOR ADMIN
# -----------------------------------------

def get_all_complaints():

    records = list(
        get_db().complaints.find().sort("created_at", -1)
    )

    # Look up every citizen and worker in one query
    user_ids = set()

    for record in records:
        user_ids.add(record["user_id"])

        if record.get("assigned_worker_id"):
            user_ids.add(record["assigned_worker_id"])

    users = {
        user["_id"]: user
        for user in get_db().users.find(
            {"_id": {"$in": list(user_ids)}}
        )
    }

    # Return (complaint, citizen) pairs for the admin page
    pairs = []

    for record in records:

        citizen = users.get(record["user_id"])
        worker = users.get(record.get("assigned_worker_id"))

        complaint = complaint_to_dict(record)

        complaint["worker_name"] = (
            worker["name"] if worker else None
        )

        pairs.append((
            complaint,
            User(citizen) if citizen else {"name": "Unknown user"}
        ))

    return pairs



# -----------------------------------------
# CHANGE A COMPLAINT'S STATUS
# -----------------------------------------

# The filter checks the current status and the update changes it
# in a single step, so a complaint cannot skip a stage.
def _move_complaint(filters, changes):

    changes["updated_at"] = datetime.now()

    result = get_db().complaints.update_one(
        filters,
        {"$set": changes}
    )

    return result.modified_count == 1


# -----------------------------------------
# VERIFY A COMPLAINT
# -----------------------------------------

def verify_complaint(complaint_id):

    object_id = to_object_id(complaint_id)

    if object_id is None:
        return False

    # Only submitted complaints can be verified
    return _move_complaint(
        {"_id": object_id, "status": "Submitted"},
        {"status": "Verified"}
    )


# -----------------------------------------
# GET ALL WORKERS
# -----------------------------------------

def get_workers():

    records = get_db().users.find(
        {"role": "worker"}
    ).sort("name", 1)

    return [User(record) for record in records]


# -----------------------------------------
# ASSIGN COMPLAINT TO WORKER
# -----------------------------------------

def assign_complaint(complaint_id, worker_id):

    object_id = to_object_id(complaint_id)
    worker_object_id = to_object_id(worker_id)

    # Check the complaint and worker IDs are valid
    if object_id is None or worker_object_id is None:
        return False

    # Ensure the selected user is actually a worker
    worker = get_db().users.find_one(
        {"_id": worker_object_id, "role": "worker"}
    )

    if worker is None:
        return False

    # Only verified complaints can be assigned
    return _move_complaint(
        {"_id": object_id, "status": "Verified"},
        {"assigned_worker_id": worker_object_id,
         "status": "Assigned"}
    )


# -----------------------------------------
# GET COMPLAINTS ASSIGNED TO A WORKER
# -----------------------------------------

def get_worker_complaints(worker_id):

    records = get_db().complaints.find(
        {"assigned_worker_id": to_object_id(worker_id)}
    ).sort("created_at", -1)

    return [complaint_to_dict(record) for record in records]


# -----------------------------------------
# WORKER STARTS WORK ON A COMPLAINT
# -----------------------------------------

def start_work_on_complaint(complaint_id, worker_id):

    object_id = to_object_id(complaint_id)
    worker_object_id = to_object_id(worker_id)

    if object_id is None or worker_object_id is None:
        return False

    # Must belong to this worker and be Assigned
    return _move_complaint(
        {"_id": object_id,
         "assigned_worker_id": worker_object_id,
         "status": "Assigned"},
        {"status": "In Progress"}
    )


# -----------------------------------------
# WORKER MARKS COMPLAINT AS DONE
# -----------------------------------------

def mark_work_done(complaint_id, worker_id, photo_filename):

    object_id = to_object_id(complaint_id)
    worker_object_id = to_object_id(worker_id)

    if object_id is None or worker_object_id is None:
        return False

    # Photograph must be provided
    if not photo_filename:
        return False

    # Must belong to this worker, be In Progress,
    # and not already be marked as done
    return _move_complaint(
        {"_id": object_id,
         "assigned_worker_id": worker_object_id,
         "status": "In Progress",
         "worker_done": False},
        {"resolution_image_filename": photo_filename,
         "worker_done": True}
    )


# -----------------------------------------
# ADMIN RESOLVES A COMPLETED COMPLAINT
# -----------------------------------------

def resolve_complaint(complaint_id):

    object_id = to_object_id(complaint_id)

    if object_id is None:
        return False

    # Must be In Progress, finished by the worker,
    # and have completion evidence
    return _move_complaint(
        {"_id": object_id,
         "status": "In Progress",
         "worker_done": True,
         "resolution_image_filename": {"$nin": [None, ""]}},
        {"status": "Resolved"}
    )


# -----------------------------------------
# GET RESOLVED COMPLAINTS FOR A CITIZEN
# -----------------------------------------

def get_resolved_complaints_by_user(user_id):

    # Show the five most recently updated complaints
    records = get_db().complaints.find(
        {"user_id": to_object_id(user_id),
         "status": "Resolved"}
    ).sort("updated_at", -1).limit(5)

    return [complaint_to_dict(record) for record in records]



# =========================================================
# COMPANIES AND PAYMENTS
# =========================================================
#
# Admin pays a company for work on a Resolved complaint.
# Payment status flow:  pending -> paid
# (Payments are only records in this demo - no real money moves.)

# -----------------------------------------
# GET ALL COMPANIES
# -----------------------------------------

def get_companies():

    records = get_db().users.find(
        {"role": "company"}
    ).sort("name", 1)

    return [User(record) for record in records]


# -----------------------------------------
# GET RESOLVED COMPLAINTS THAT HAVE NO PAYMENT YET
# -----------------------------------------

def get_resolved_without_payment():

    paid_ids = get_db().payments.distinct("complaint_id")

    records = get_db().complaints.find(
        {"status": "Resolved", "_id": {"$nin": paid_ids}}
    ).sort("updated_at", -1)

    return [complaint_to_dict(record) for record in records]


# -----------------------------------------
# CREATE A PAYMENT FOR A RESOLVED COMPLAINT
# -----------------------------------------

def create_payment(complaint_id, company_id, amount_text):

    complaint_object_id = to_object_id(complaint_id)
    company_object_id = to_object_id(company_id)

    if complaint_object_id is None or company_object_id is None:
        return False

    # Read the amount as money (two decimal places)
    try:
        amount = Decimal(str(amount_text).strip())

    except InvalidOperation:
        return False

    if not amount.is_finite() or amount <= 0 or amount > 1000000:
        return False

    amount = float(round(amount, 2))

    # The complaint must be resolved
    complaint = get_db().complaints.find_one(
        {"_id": complaint_object_id, "status": "Resolved"}
    )

    if complaint is None:
        return False

    # The selected user must be a company
    company = get_db().users.find_one(
        {"_id": company_object_id, "role": "company"}
    )

    if company is None:
        return False

    document = {
        "complaint_id": complaint_object_id,
        "company_id": company_object_id,
        "worker_id": complaint.get("assigned_worker_id"),
        "amount": amount,
        "status": "pending",
        "reference": (
            "PAY-"
            + datetime.now().strftime("%Y%m%d")
            + "-"
            + secrets.token_hex(2).upper()
        ),
        "note": "",
        "created_at": datetime.now(),
        "paid_at": None
    }

    # payments.complaint_id is unique (see init_db.py),
    # so one complaint can only be paid once
    try:
        get_db().payments.insert_one(document)

    except DuplicateKeyError:
        return False

    return True


# -----------------------------------------
# ADMIN MARKS A PAYMENT AS PAID
# -----------------------------------------

def mark_payment_paid(payment_id):

    object_id = to_object_id(payment_id)

    if object_id is None:
        return False

    result = get_db().payments.update_one(
        {"_id": object_id, "status": "pending"},
        {"$set": {"status": "paid", "paid_at": datetime.now()}}
    )

    return result.modified_count == 1


# -----------------------------------------
# GET PAYMENTS (all, or for one company)
# -----------------------------------------

def get_payments(company_id=None):

    filters = {}

    if company_id is not None:
        filters["company_id"] = to_object_id(company_id)

    records = list(
        get_db().payments.find(filters).sort("created_at", -1)
    )

    # Look up the related complaints and companies
    complaints = {
        complaint["_id"]: complaint
        for complaint in get_db().complaints.find(
            {"_id": {"$in": [r["complaint_id"] for r in records]}}
        )
    }

    companies = {
        company["_id"]: company
        for company in get_db().users.find(
            {"_id": {"$in": [r["company_id"] for r in records]}}
        )
    }

    payments = []

    for record in records:

        payment = dict(record)

        payment["id"] = str(payment.pop("_id"))

        complaint = complaints.get(record["complaint_id"], {})
        company = companies.get(record["company_id"], {})

        payment["complaint_ref"] = str(record["complaint_id"])[-6:]
        payment["complaint_type"] = complaint.get("type", "")
        payment["complaint_location"] = complaint.get("location", "")
        payment["company_name"] = company.get("name", "Unknown")

        payments.append(payment)

    return payments
