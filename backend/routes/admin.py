
from flask import (
    Blueprint,
    render_template,
    abort,
    redirect,
    url_for,
    flash,
    request
)
from flask_login import login_required, current_user


from db_helpers import (
    get_all_complaints,
    verify_complaint,
    get_workers,
    assign_complaint,
    resolve_complaint
)



# Create the Admin Blueprint
admin_bp = Blueprint("admin", __name__)



# -----------------------------------------
# ADMIN DASHBOARD
# -----------------------------------------

@admin_bp.route("/admin")
@login_required
def dashboard():

    # Only admins can access this page
    if current_user.role != "admin":
        abort(403)

    # Retrieve all complaints
    complaints = get_all_complaints()

    # Retrieve available workers
    workers = get_workers()

    # Pass both lists to the HTML template
    return render_template(
        "admin_dashboard.html",
        complaints=complaints,
        workers=workers
    )



# -----------------------------------------
# ADMIN - VERIFY COMPLAINT
# -----------------------------------------

@admin_bp.route(
    "/admin/verify/<int:complaint_id>",
    methods=["POST"]
)
@login_required
def verify(complaint_id):

    # Only administrators can verify complaints
    if current_user.role != "admin":
        abort(403)

    # Update the complaint using our database helper
    success = verify_complaint(complaint_id)

    if success:
        flash(
            "Complaint verified successfully!",
            "success"
        )
    else:
        flash(
            "Complaint not found or already processed.",
            "warning"
        )

    # Return to the Admin Dashboard
    return redirect(url_for("admin.dashboard"))



# -----------------------------------------
# ADMIN - ASSIGN COMPLAINT
# -----------------------------------------

@admin_bp.route(
    "/admin/assign/<int:complaint_id>",
    methods=["POST"]
)
@login_required
def assign(complaint_id):

    # Only admins can assign complaints
    if current_user.role != "admin":
        abort(403)

    # Read the selected worker's ID
    worker_id = request.form.get(
        "worker_id",
        type=int
    )

    # Assign the complaint using our helper
    success = assign_complaint(
        complaint_id,
        worker_id
    )

    if success:
        flash(
            "Complaint assigned successfully!",
            "success"
        )
    else:
        flash(
            "Unable to assign complaint. Check its status and worker.",
            "danger"
        )

    # Return to Admin Dashboard
    return redirect(url_for("admin.dashboard"))



# -----------------------------------------
# ADMIN - RESOLVE COMPLAINT
# -----------------------------------------

@admin_bp.route(
    "/admin/resolve/<int:complaint_id>",
    methods=["POST"]
)
@login_required
def resolve(complaint_id):

    # Only admin users can resolve complaints
    if current_user.role != "admin":
        abort(403)

    # Update the complaint in MySQL
    success = resolve_complaint(complaint_id)

    if success:
        flash(
            "Complaint resolved successfully!",
            "success"
        )
    else:
        flash(
            "Cannot resolve complaint. "
            "Worker completion and photo are required.",
            "danger"
        )

    # Return to the Admin Dashboard
    return redirect(url_for("admin.dashboard"))
