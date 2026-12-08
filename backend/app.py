from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from .database import get_db_connection, create_tables
from functools import wraps
import os
from flask import send_from_directory

app = Flask(__name__)
@app.route("/sw.js")
def service_worker():
    return send_from_directory(
    os.path.dirname(os.path.abspath(__file__)),
        "sw.js",
        mimetype="application/javascript"
    )

app.secret_key = os.environ.get(
    "CIVICFLOW_SECRET_KEY",
    "development-secret-key-change-before-deployment"
)


# Login required decorator
def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return function(*args, **kwargs)
    return wrapper

# Admin Access Protection
def admin_required(view_function):
    @wraps(view_function)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))

        if session.get("user_role") != "admin":
            flash("Access denied! Admin only.")
            return redirect(url_for("home"))

        return view_function(*args, **kwargs)

    return decorated_function

# Home page
@app.route("/")
def home():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not full_name or not email or len(password) < 8:
            flash("Please enter valid details. Password must be at least 8 characters.")
            return redirect(url_for("register"))

        hashed_password = generate_password_hash(password)

        connection = get_db_connection()

        try:
            connection.execute(
                """
                INSERT INTO users (full_name, email, password)
                VALUES (?, ?, ?)
                """,
                (full_name, email, hashed_password)
            )

            connection.execute(
                """
                INSERT INTO notifications
                (title, message, notification_type)
                VALUES (?, ?, ?)
                """,
                (
                    "New User Registration",
                    f"{full_name} has registered on CIVICFLOW.",
                    "user"
                )
            )

            connection.commit()

            flash("Account created successfully! Please login.")
            return redirect(url_for("login"))

        except Exception as e:
            connection.rollback()
            print("REGISTRATION ERROR:", repr(e))
            flash("Registration failed. Please check the server error.")

        finally:
            connection.close()

    return render_template("register.html")


# Login
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        connection = get_db_connection()

        user = connection.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        connection.close()

        if user and check_password_hash(user["password"], password):

            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["full_name"]

            
            session["user_role"] = (
               "admin"
               if email == "singhneyasha66@gmail.com"
               else "citizen"
       )

            flash("Your account role: " + session["user_role"])

            

            print("LOGIN ROLE:", session.get("user_role"))

            return redirect(url_for("dashboard"))

        flash("Invalid email or password.")

    return render_template("login.html")

# Dashboard
@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html")


# Logout
@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("home"))

# AI Citizen Assistant
@app.route("/assistant")
@login_required
def assistant():
    return render_template("assistant.html")

# Government Scheme Finder
@app.route("/schemes")
@login_required
def schemes():
    return render_template("schemes.html")

# Smart Document Assistant
@app.route("/documents")
@login_required
def documents():
    return render_template("documents.html")

# Application Tracker
@app.route("/tracker")
@login_required
def tracker():
    return render_template("tracker.html")


# Smart Analytics & Insights
@app.route("/analytics")
@login_required
def analytics():

    connection = get_db_connection()

    total_users = connection.execute(
        "SELECT COUNT(*) FROM users"
    ).fetchone()[0]

    total_grievances = connection.execute(
        "SELECT COUNT(*) FROM grievances"
    ).fetchone()[0]

    pending_grievances = connection.execute(
        "SELECT COUNT(*) FROM grievances WHERE status = 'Pending'"
    ).fetchone()[0]

    in_progress_grievances = connection.execute(
        "SELECT COUNT(*) FROM grievances WHERE status = 'In Progress'"
    ).fetchone()[0]

    resolved_grievances = connection.execute(
        "SELECT COUNT(*) FROM grievances WHERE status = 'Resolved'"
    ).fetchone()[0]

    resolution_rate = (
        round((resolved_grievances / total_grievances) * 100, 1)
        if total_grievances > 0 else 0
    )

    # Category-wise Complaint Analysis
    category_stats = connection.execute(
        """
        SELECT category, COUNT(*) AS total
        FROM grievances
        GROUP BY category
        ORDER BY total DESC
        """
    ).fetchall()

    # Monthly Complaint Trends
    monthly_stats = connection.execute(
        """
        SELECT strftime('%Y-%m', created_at) AS month,
               COUNT(*) AS total
        FROM grievances
        GROUP BY strftime('%Y-%m', created_at)
        ORDER BY month ASC
        """
    ).fetchall()

        # Personal Civic Activity
    user_id = session.get("user_id")

    personal_total = connection.execute(
        "SELECT COUNT(*) FROM grievances WHERE user_id = ?",
        (user_id,)
    ).fetchone()[0]

    personal_pending = connection.execute(
        "SELECT COUNT(*) FROM grievances WHERE user_id = ? AND status = 'Pending'",
        (user_id,)
    ).fetchone()[0]

    personal_progress = connection.execute(
        "SELECT COUNT(*) FROM grievances WHERE user_id = ? AND status = 'In Progress'",
        (user_id,)
    ).fetchone()[0]

    personal_resolved = connection.execute(
        "SELECT COUNT(*) FROM grievances WHERE user_id = ? AND status = 'Resolved'",
        (user_id,)
    ).fetchone()[0]

    # Smart Insights
    smart_insights = []

    if total_grievances == 0:
        smart_insights.append(
            "No complaints have been submitted yet."
        )
    else:
        smart_insights.append(
            f"Your platform has received {total_grievances} complaints."
        )

        if category_stats:
            top_category = category_stats[0]["category"]
            top_category_count = category_stats[0]["total"]

            smart_insights.append(
                f"{top_category} has the highest number of complaints "
                f"with {top_category_count} reports."
            )

        smart_insights.append(
            f"{pending_grievances} complaints are currently pending."
        )

        smart_insights.append(
            f"The overall complaint resolution rate is {resolution_rate}%."
        )

    connection.close()

    return render_template(
        "analytics.html",
        total_users=total_users,
        total_grievances=total_grievances,
        pending_grievances=pending_grievances,
        in_progress_grievances=in_progress_grievances,
        resolved_grievances=resolved_grievances,
        resolution_rate=resolution_rate,
        category_stats=category_stats,
        monthly_stats=monthly_stats,
        smart_insights=smart_insights,
        personal_total=personal_total,
        personal_pending=personal_pending,
        personal_progress=personal_progress,
        personal_resolved=personal_resolved
    )


   
# Public Grievance System
@app.route("/grievance", methods=["GET", "POST"])
@login_required
def grievance():

    user_id = session.get("user_id")

    if request.method == "POST":

        category = request.form.get("category", "").strip()
        location = request.form.get("location", "").strip()
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()

        if not all([category, location, title, description]):
            flash("Please fill in all complaint details.")
            return redirect(url_for("grievance"))

        connection = get_db_connection()

        connection.execute(
            """
            INSERT INTO notifications
            (title, message, notification_type)
            VALUES (?, ?, ?)
            """,
            (
                "New Grievance Submitted",
                f"A new grievance has been submitted: {title}",
                "grievance"
            )
        )

        connection.commit()
        connection.close()

        flash("Your complaint has been submitted successfully!")
        return redirect(url_for("grievance"))

    connection = get_db_connection()

    complaints = connection.execute(
        """
        SELECT * FROM grievances
        WHERE user_id = ?
        ORDER BY id DESC
        """,
        (user_id,)
    ).fetchall()

    connection.close()

    return render_template(
        "grievance.html",
        complaints=complaints
    )



# Government Service Directory
@app.route("/services")
@login_required
def services():
    return render_template("services.html")

# AI Eligibility Checker
@app.route("/eligibility")
@login_required
def eligibility():
    return render_template("eligibility.html")

# Multilingual Voice Assistant
@app.route("/voice")
@login_required
def voice():
    return render_template("voice.html")

# Smart Notifications
@app.route("/notifications")
@login_required
def notifications():
    return render_template("notifications.html")

# Citizen Profile
@app.route("/profile")
@login_required
def profile():

    user_id = session.get("user_id")

    connection = get_db_connection()

    user = connection.execute(
        "SELECT id, full_name, email, created_at FROM users WHERE id = ?",
        (user_id,)
    ).fetchone()

    connection.close()

    if user is None:
        return redirect(url_for("login"))

    return render_template("profile.html", user=user)

# Admin Dashboard
@app.route("/admin")
@admin_required
def admin_dashboard():

    connection = get_db_connection()

    total_users = connection.execute(
        "SELECT COUNT(*) FROM users"
    ).fetchone()[0]

    users = connection.execute(
        "SELECT id, full_name, email, created_at FROM users ORDER BY id DESC"
    ).fetchall()

    total_grievances = connection.execute(
        "SELECT COUNT(*) FROM grievances"
    ).fetchone()[0]

    pending_grievances = connection.execute(
        "SELECT COUNT(*) FROM grievances WHERE status = 'Pending'"
    ).fetchone()[0]

    progress_grievances = connection.execute(
        "SELECT COUNT(*) FROM grievances WHERE status = 'In Progress'"
    ).fetchone()[0]

   
    resolved_grievances = connection.execute(
       "SELECT COUNT(*) FROM grievances WHERE status = 'Resolved'"
    ).fetchone()[0]

    resolution_percentage = (
      round((resolved_grievances / total_grievances) * 100, 2)
      if total_grievances > 0
      else 0
   )

    recent_grievances = connection.execute(
    """
    SELECT
        grievances.id,
        grievances.subject,
        grievances.category,
        grievances.status,
        grievances.created_at,
        users.full_name
    FROM grievances
    JOIN users ON grievances.user_id = users.id
    ORDER BY grievances.id DESC
    LIMIT 5
    """
).fetchall()

    notifications = connection.execute(
        """
        SELECT id, title, message, notification_type, is_read, created_at
        FROM notifications
        ORDER BY id DESC
        LIMIT 20
        """
    ).fetchall()

    unread_notifications = connection.execute(
        "SELECT COUNT(*) FROM notifications WHERE is_read = 0"
    ).fetchone()[0]

    total_notifications = connection.execute(
        "SELECT COUNT(*) FROM notifications"
    ).fetchone()[0]

    read_notifications = connection.execute(
       "SELECT COUNT(*) FROM notifications WHERE is_read = 1"
    ).fetchone()[0]

    connection.close()

    return render_template(
        "admin.html",
        total_users=total_users,
        users=users,
        total_grievances=total_grievances,
        pending_grievances=pending_grievances,
        progress_grievances=progress_grievances,
        resolved_grievances=resolved_grievances,
        resolution_percentage=resolution_percentage,
        recent_grievances=recent_grievances,
        notifications=notifications,
        unread_notifications=unread_notifications,
        total_notifications=total_notifications,
        read_notifications=read_notifications
    )

# Mark Notification as Read
@app.route("/admin/notifications/read/<int:notification_id>", methods=["POST"])
@admin_required
def mark_notification_read(notification_id):

    connection = get_db_connection()

    connection.execute(
        "UPDATE notifications SET is_read = 1 WHERE id = ?",
        (notification_id,)
    )

    connection.commit()
    connection.close()

    flash("Notification marked as read.")

    return redirect(url_for("admin_dashboard"))

# Delete Notification
@app.route("/admin/notifications/delete/<int:notification_id>", methods=["POST"])
@admin_required
def delete_notification(notification_id):

    connection = get_db_connection()

    connection.execute(
        "DELETE FROM notifications WHERE id = ?",
        (notification_id,)
    )

    connection.commit()
    connection.close()

    flash("Notification deleted successfully.")

    return redirect(url_for("admin_dashboard"))

# Admin Grievance Management
@app.route("/admin/grievances")
@admin_required
def admin_grievances():

    connection = get_db_connection()

    grievances = connection.execute(
        """
        SELECT
            grievances.*,
            users.full_name,
            users.email
        FROM grievances
        JOIN users ON grievances.user_id = users.id
        ORDER BY grievances.id DESC
        """
    ).fetchall()

    connection.close()

    return render_template(
        "admin_grievances.html",
        grievances=grievances
    )

# Update Grievance Status
@app.route("/admin/grievances/<int:grievance_id>/status", methods=["POST"])
@admin_required
def update_grievance_status(grievance_id):

    status = request.form.get("status", "").strip()

    allowed_statuses = ["Pending", "In Progress", "Resolved"]

    if status not in allowed_statuses:
        flash("Invalid grievance status.")
        return redirect(url_for("admin_grievances"))

    connection = get_db_connection()

    connection.execute(
        "UPDATE grievances SET status = ? WHERE id = ?",
        (status, grievance_id)
    )

    connection.commit()
    connection.close()

    flash("Grievance status updated successfully!")

    return redirect(url_for("admin_grievances"))

# Delete Grievance
@app.route("/admin/grievances/<int:grievance_id>/delete", methods=["POST"])
@admin_required
def delete_grievance(grievance_id):

    connection = get_db_connection()

    result = connection.execute(
        "DELETE FROM grievances WHERE id = ?",
        (grievance_id,)
    )

    deleted_count = result.rowcount

    connection.commit()
    connection.close()

    if deleted_count == 0:
        flash("Grievance not found.")
    else:
        flash("Grievance deleted successfully!")

    return redirect(url_for("admin_grievances"))

# AI Citizen Assistant Chat API
@app.route("/assistant/chat", methods=["POST"])
@login_required
def assistant_chat():

    data = request.get_json(silent=True) or {}
    question = data.get("question", "").strip().lower()

    if not question:
        return jsonify({"reply": "Please type your question first."}), 400

    if "scheme" in question or "yojana" in question:
        reply = (
            "I can help you understand government schemes. "
            "Please tell me your state, age group and which type of "
            "scheme you are looking for. Verify scheme details on the "
            "official government portal."
        )

    elif "document" in question or "certificate" in question:
        reply = (
            "Documents depend on the service. Common documents may include "
            "identity proof, address proof and photographs. Tell me which "
            "certificate or service you need."
        )

    elif "eligibility" in question or "eligible" in question:
        reply = (
            "Eligibility depends on the specific scheme or service. "
            "Tell me its name and your state so I can guide you."
        )

    elif "application" in question or "apply" in question:
        reply = (
            "I can guide you through an application process. "
            "Please tell me the name of the scheme or government service."
        )

    else:
        reply = (
            "I am your CIVICFLOW Citizen Assistant. I can guide you about "
            "government schemes, documents, eligibility and applications. "
            "Please ask a more specific question."
        )

    return jsonify({"reply": reply})


# Delete Registered User
@app.route("/admin/delete-user/<int:user_id>", methods=["POST"])
@admin_required
def delete_user(user_id):

    connection = get_db_connection()

    user = connection.execute(
        "SELECT email FROM users WHERE id = ?",
        (user_id,)
    ).fetchone()

    if user is None:
        connection.close()
        flash("User not found.")
        return redirect(url_for("admin_dashboard"))

    if user["email"].strip().lower() == "singhneyasha66@gmail.com":
        connection.close()
        flash("Admin account cannot be deleted.")
        return redirect(url_for("admin_dashboard"))

    connection.execute(
        "DELETE FROM users WHERE id = ?",
        (user_id,)
    )

    connection.commit()
    connection.close()

    flash("User deleted successfully!")
    return redirect(url_for("admin_dashboard"))


# Bulk Delete Users
@app.route("/admin/bulk-delete", methods=["POST"])
@admin_required
def bulk_delete_users():

    selected_users = request.form.getlist("user_ids")

    if not selected_users:
        flash("Please select at least one user.")
        return redirect(url_for("admin_dashboard"))

    try:
        user_ids = [int(user_id) for user_id in selected_users]
    except ValueError:
        flash("Invalid user selection.")
        return redirect(url_for("admin_dashboard"))

    connection = get_db_connection()

    placeholders = ",".join("?" for _ in user_ids)

    result = connection.execute(
        f"""
        DELETE FROM users
        WHERE id IN ({placeholders})
        AND LOWER(TRIM(email)) != ?
        """,
        (*user_ids, "singhneyasha66@gmail.com")
    )

    deleted_count = result.rowcount

    connection.commit()
    connection.close()

    flash(f"{deleted_count} user(s) deleted successfully!")

    return redirect(url_for("admin_dashboard"))


create_tables()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)