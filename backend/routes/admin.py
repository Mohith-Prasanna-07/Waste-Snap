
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
    resolve_complaint,
    get_companies,
    get_resolved_without_payment,
    get_payments,
    create_payment,
    mark_payment_paid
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
    "/admin/verify/<complaint_id>",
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
    "/admin/assign/<complaint_id>",
    methods=["POST"]
)
@login_required
def assign(complaint_id):

    # Only admins can assign complaints
    if current_user.role != "admin":
        abort(403)

    # Read the selected worker's ID
    worker_id = request.form.get("worker_id")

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
    "/admin/resolve/<complaint_id>",
    methods=["POST"]
)
@login_required
def resolve(complaint_id):

    # Only admin users can resolve complaints
    if current_user.role != "admin":
        abort(403)

    # Update the complaint in MongoDB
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



# -----------------------------------------
# ADMIN - PAYMENTS PAGE
# -----------------------------------------

@admin_bp.route("/admin/payments")
@login_required
def payments():

    if current_user.role != "admin":
        abort(403)

    return render_template(
        "admin_payments.html",
        unpaid_complaints=get_resolved_without_payment(),
        companies=get_companies(),
        payments=get_payments()
    )



# -----------------------------------------
# ADMIN - PAY A COMPANY FOR A RESOLVED COMPLAINT
# -----------------------------------------

@admin_bp.route(
    "/admin/payments/create/<complaint_id>",
    methods=["POST"]
)
@login_required
def create_company_payment(complaint_id):

    if current_user.role != "admin":
        abort(403)

    success = create_payment(
        complaint_id,
        request.form.get("company_id"),
        request.form.get("amount", "")
    )

    if success:
        flash("Payment created for the company.", "success")
    else:
        flash(
            "Could not create the payment. Choose a company "
            "and enter an amount above 0.",
            "danger"
        )

    return redirect(url_for("admin.payments"))



# -----------------------------------------
# ADMIN - MARK A PAYMENT AS PAID
# -----------------------------------------

@admin_bp.route(
    "/admin/payments/pay/<payment_id>",
    methods=["POST"]
)
@login_required
def pay(payment_id):

    if current_user.role != "admin":
        abort(403)

    if mark_payment_paid(payment_id):
        flash("Payment marked as paid.", "success")
    else:
        flash("Payment not found or already paid.", "warning")

    return redirect(url_for("admin.payments"))
