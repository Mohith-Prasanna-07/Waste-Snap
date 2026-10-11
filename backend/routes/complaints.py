
import os
from uuid import uuid4

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    abort,
    current_app
)

from flask_login import login_required, current_user
from werkzeug.utils import secure_filename

from db_helpers import create_complaint, get_complaints_by_user


# Create Blueprint
complaints_bp = Blueprint("complaints", __name__)

# Complaint types shown in the report form
ISSUE_TYPES = [
    "Garbage accumulation",
    "Illegal dumping",
    "Overflowing bin",
    "Plastic waste",
    "Construction waste",
    "Pothole",
    "Other"
]

# Allowed photograph formats
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


# -----------------------------------------
# REPORT A CIVIC ISSUE
# -----------------------------------------

@complaints_bp.route("/report", methods=["GET", "POST"])
@login_required
def report_issue():

    # Only citizens can submit complaints
    if current_user.role != "citizen":
        abort(403)

    # Display the reporting form
    if request.method == "GET":
        return render_template(
            "report_issue.html",
            issue_types=ISSUE_TYPES
        )

    # Read information from the form
    issue_type = request.form.get("type", "").strip()
    description = request.form.get("description", "").strip()
    location = request.form.get("location", "").strip()
    image = request.files.get("image")

    # Validate required fields
    if issue_type not in ISSUE_TYPES:
        flash("Please select a valid issue type.", "danger")
        return redirect(url_for("complaints.report_issue"))

    if not description or not location:
        flash("Please fill in all fields.", "danger")
        return redirect(url_for("complaints.report_issue"))

    if len(description) > 2000:
        flash("Description is too long.", "danger")
        return redirect(url_for("complaints.report_issue"))

    if len(location) > 255:
        flash("Location is too long.", "danger")
        return redirect(url_for("complaints.report_issue"))

    # Make sure a photograph was uploaded
    if not image or not image.filename:
        flash("Please upload a photograph.", "danger")
        return redirect(url_for("complaints.report_issue"))

    # Check the uploaded file extension
    safe_name = secure_filename(image.filename)

    if "." not in safe_name:
        flash("Invalid image file.", "danger")
        return redirect(url_for("complaints.report_issue"))

    extension = safe_name.rsplit(".", 1)[1].lower()

    if extension not in ALLOWED_EXTENSIONS:
        flash("Only JPG, PNG and WEBP images are allowed.", "danger")
        return redirect(url_for("complaints.report_issue"))

    # Generate a unique filename to prevent duplicates
    filename = f"{uuid4().hex}.{extension}"

    # Save the photograph in static/uploads
    upload_folder = os.path.join(
        current_app.static_folder, "uploads"
    )

    os.makedirs(upload_folder, exist_ok=True)

    image.save(os.path.join(upload_folder, filename))

    # Save complaint details in MongoDB
    create_complaint(
        user_id=current_user.id,
        issue_type=issue_type,
        description=description,
        location=location,
        image_filename=filename
    )

    flash("Complaint submitted successfully!", "success")

    return redirect(url_for("dashboard", role="citizen"))



# -----------------------------------------
# VIEW MY COMPLAINTS
# -----------------------------------------

@complaints_bp.route("/my-complaints")
@login_required
def my_complaints():

    # Only citizens can access this page
    if current_user.role != "citizen":
        abort(403)

    # Get complaints submitted by logged-in citizen
    complaints = get_complaints_by_user(current_user.id)

    # Send complaint data to the HTML page
    return render_template(
        "my_complaints.html",
        complaints=complaints
    )
