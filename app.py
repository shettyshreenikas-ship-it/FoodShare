
import os
import sqlite3
from functools import wraps
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash
)
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "foodshare-local-dev-key")

DB = os.getenv(
    "FOODSHARE_DB",
    os.path.join(os.path.dirname(__file__), "foodshare.db")
)



def get_db():
    os.makedirs(os.path.dirname(DB) or ".", exist_ok=True)
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS donations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            donor_id INTEGER NOT NULL,
            food_name TEXT NOT NULL,
            category TEXT,
            quantity TEXT NOT NULL,
            location TEXT NOT NULL,
            expiry TEXT NOT NULL,
            description TEXT,
            status TEXT DEFAULT 'Available'
        );

        CREATE TABLE IF NOT EXISTS food_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            donation_id INTEGER NOT NULL,
            receiver_id INTEGER NOT NULL,
            status TEXT DEFAULT 'Pending'
        );
        """)

        admin = db.execute(
            "SELECT id FROM users WHERE email=?",
            ("admin@foodshare.com",)
        ).fetchone()

        if not admin:
            db.execute(
                "INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
                ("Administrator", "admin@foodshare.com",
                 generate_password_hash("Admin@123"), "admin")
            )

def login_required(role=None):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login"))
            if role and session.get("role") != role:
                flash("You are not authorized to access that page.", "error")
                return redirect(url_for("home"))
            return func(*args, **kwargs)
        return wrapper
    return decorator

@app.route("/")
def home():
    with get_db() as db:
        donations = db.execute(
            "SELECT * FROM donations WHERE status='Available' ORDER BY id DESC LIMIT 6"
        ).fetchall()
        stats = {
            "donations": db.execute("SELECT COUNT(*) FROM donations").fetchone()[0],
            "users": db.execute("SELECT COUNT(*) FROM users WHERE role!='admin'").fetchone()[0],
            "requests": db.execute("SELECT COUNT(*) FROM food_requests").fetchone()[0]
        }
    return render_template("index.html", donations=donations, stats=stats)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "")

        if not name or not email or len(password) < 6:
            flash("Enter all details. Password must have at least 6 characters.", "error")
        elif role not in ("donor", "receiver"):
            flash("Select a valid account type.", "error")
        else:
            try:
                with get_db() as db:
                    db.execute(
                        "INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
                        (name, email, generate_password_hash(password), role)
                    )
                flash("Account created! Please log in.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("This email is already registered.", "error")

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        with get_db() as db:
            user = db.execute(
                "SELECT * FROM users WHERE email=?", (email,)
            ).fetchone()

        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"]
            session["email"] = user["email"]
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "error")

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("home"))

@app.route("/dashboard")
@login_required()
def dashboard():
    role = session["role"]
    if role == "donor":
        return redirect(url_for("donor_dashboard"))
    if role == "receiver":
        return redirect(url_for("receiver_dashboard"))
    return redirect(url_for("admin_dashboard"))

@app.route("/donor")
@login_required("donor")
def donor_dashboard():
    with get_db() as db:
        donations = db.execute(
            "SELECT * FROM donations WHERE donor_id=? ORDER BY id DESC",
            (session["user_id"],)
        ).fetchall()
        total = len(donations)
        available = sum(d["status"] == "Available" for d in donations)
        requests = db.execute("""
            SELECT r.id AS request_id, r.status AS request_status,
                   d.food_name, d.quantity, u.name AS receiver_name
            FROM food_requests r
            JOIN donations d ON r.donation_id=d.id
            JOIN users u ON r.receiver_id=u.id
            WHERE d.donor_id=? ORDER BY r.id DESC
        """, (session["user_id"],)).fetchall()

    return render_template(
        "donor.html", donations=donations,
        total=total, available=available, requests=requests
    )

@app.route("/donate", methods=["POST"])
@login_required("donor")
def donate():
    fields = [
        request.form.get("food_name", "").strip(),
        request.form.get("quantity", "").strip(),
        request.form.get("location", "").strip(),
        request.form.get("expiry", "").strip()
    ]

    if not all(fields):
        flash("Please complete all required donation details.", "error")
    else:
        with get_db() as db:
            db.execute("""
                INSERT INTO donations
                (donor_id,food_name,category,quantity,location,expiry,description)
                VALUES(?,?,?,?,?,?,?)
            """, (
                session["user_id"], fields[0],
                request.form.get("category", "Other"),
                fields[1], fields[2], fields[3],
                request.form.get("description", "")
            ))
        flash("Your food donation has been published!", "success")

    return redirect(url_for("donor_dashboard"))

@app.route("/receiver")
@login_required("receiver")
def receiver_dashboard():
    with get_db() as db:
        donations = db.execute("""
            SELECT d.*, u.name AS donor_name
            FROM donations d JOIN users u ON d.donor_id=u.id
            WHERE d.status='Available' ORDER BY d.id DESC
        """).fetchall()

        requests = db.execute("""
            SELECT r.id, r.status, d.food_name, d.quantity, d.location
            FROM food_requests r JOIN donations d ON r.donation_id=d.id
            WHERE r.receiver_id=? ORDER BY r.id DESC
        """, (session["user_id"],)).fetchall()

        requested = {
            r["donation_id"] for r in db.execute(
                "SELECT donation_id FROM food_requests WHERE receiver_id=?",
                (session["user_id"],)
            ).fetchall()
        }

    return render_template(
        "receiver.html", donations=donations,
        requests=requests, requested=requested
    )

@app.route("/request-food/<int:donation_id>", methods=["POST"])
@login_required("receiver")
def request_food(donation_id):
    with get_db() as db:
        donation = db.execute(
            "SELECT * FROM donations WHERE id=? AND status='Available'",
            (donation_id,)
        ).fetchone()

        existing = db.execute(
            "SELECT id FROM food_requests WHERE donation_id=? AND receiver_id=?",
            (donation_id, session["user_id"])
        ).fetchone()

        if donation and not existing and donation["donor_id"] != session["user_id"]:
            db.execute(
                "INSERT INTO food_requests(donation_id,receiver_id) VALUES(?,?)",
                (donation_id, session["user_id"])
            )
            flash("Food request submitted successfully!", "success")
        else:
            flash("This donation is unavailable or already requested.", "error")

    return redirect(url_for("receiver_dashboard"))

@app.route("/admin")
@login_required("admin")
def admin_dashboard():
    with get_db() as db:
        users = db.execute(
            "SELECT id,name,email,role FROM users ORDER BY id DESC"
        ).fetchall()
        donations = db.execute("""
            SELECT d.*, u.name AS donor_name
            FROM donations d JOIN users u ON d.donor_id=u.id
            ORDER BY d.id DESC
        """).fetchall()
        requests = db.execute("""
            SELECT r.id,r.status,d.food_name,u.name AS receiver_name
            FROM food_requests r
            JOIN donations d ON r.donation_id=d.id
            JOIN users u ON r.receiver_id=u.id
            ORDER BY r.id DESC
        """).fetchall()

        counts = {
            "users": len(users),
            "donations": len(donations),
            "requests": len(requests)
        }

    return render_template(
        "admin.html", users=users, donations=donations,
        requests=requests, counts=counts
    )

@app.route("/admin/request/<int:request_id>/<action>", methods=["POST"])
@login_required("admin")
def manage_request(request_id, action):
    if action not in ("approve", "reject", "complete"):
        flash("Invalid action.", "error")
        return redirect(url_for("admin_dashboard"))

    new_status = {
        "approve": "Approved",
        "reject": "Rejected",
        "complete": "Completed"
    }[action]

    with get_db() as db:
        item = db.execute(
            "SELECT * FROM food_requests WHERE id=?", (request_id,)
        ).fetchone()

        if item:
            db.execute(
                "UPDATE food_requests SET status=? WHERE id=?",
                (new_status, request_id)
            )
            if new_status in ("Approved", "Completed"):
                db.execute(
                    "UPDATE donations SET status='Reserved' WHERE id=?",
                    (item["donation_id"],)
                )
            elif new_status == "Rejected":
                db.execute(
                    "UPDATE donations SET status='Available' WHERE id=?",
                    (item["donation_id"],)
                )
            flash("Request status updated.", "success")

    return redirect(url_for("admin_dashboard"))

@app.route("/health")
def health():
    return {"status": "healthy", "application": "FoodShare"}

init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)