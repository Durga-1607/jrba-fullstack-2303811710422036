
import os
import sqlite3
from pathlib import Path
from datetime import datetime
import pricing
from flask import Flask, g, jsonify, request, session
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import re


# ==========================================
# 1. CREATE FLASK APPLICATION
# ==========================================

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "development-secret-key-change-later"
)

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
BASE_DIR = Path(__file__).resolve().parent

DATABASE_PATH = os.environ.get(
    "DATABASE_PATH",
    str(BASE_DIR / "arena.db")
)


# ==========================================
# 2. SAMPLE USER PASSWORDS
# ==========================================

SEED_PASSWORDS = {
    "nandhini@aadukalam.in": "Staff@2026",
    "arun@example.com": "Arun@2026",
    "divya@example.com": "Divya@2026",
    "farhan@example.com": "Farhan@2026"
}


# ==========================================
# 3. DATABASE CONNECTION
# ==========================================

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")

    return g.db


# ==========================================
# 4. CLOSE DATABASE CONNECTION
# ==========================================

@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)

    if db is not None:
        db.close()
# ==========================================
# LOGIN AND STAFF PROTECTION
# ==========================================

def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):

        if "user_id" not in session:
            return jsonify({
                "error": "Login required"
            }), 401

        return view(*args, **kwargs)

    return wrapped_view


def staff_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):

        if "user_id" not in session:
            return jsonify({
                "error": "Login required"
            }), 401

        db = get_db()

        user = db.execute(
            """
            SELECT role
            FROM users
            WHERE id = ?
            """,
            (session["user_id"],)
        ).fetchone()

        if user is None or user["role"] != "staff":
            return jsonify({
                "error": "Staff only"
            }), 403

        return view(*args, **kwargs)

    return wrapped_view
# ==========================================
# INPUT VALIDATION HELPERS
# ==========================================

def is_valid_email(email):
    """Check whether the email address has a valid format."""
    return re.match(
        r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
        email
    ) is not None


def is_valid_password(password):
    """Password must have at least 8 characters, a letter and a digit."""
    return (
        len(password) >= 8
        and re.search(r"[A-Za-z]", password) is not None
        and re.search(r"\d", password) is not None
    )

# ==========================================
# 5. INITIALIZE DATABASE
# ==========================================

def init_db():
    db = sqlite3.connect(DATABASE_PATH)

    try:
        db.execute("PRAGMA foreign_keys = ON")

        schema_path = BASE_DIR / "schema.sql"
        seed_path = BASE_DIR / "seed.sql"

        # Create database tables
        db.executescript(
            schema_path.read_text(encoding="utf-8")
        )

        # Insert sample data
        db.executescript(
            seed_path.read_text(encoding="utf-8")
        )

        # Hash sample user passwords
        for email, password in SEED_PASSWORDS.items():
            password_hash = generate_password_hash(password)

            db.execute(
                """
                UPDATE users
                SET password_hash = ?
                WHERE email = ?
                """,
                (password_hash, email)
            )

        db.commit()

    finally:
        db.close()


# ==========================================
# 6. CREATE DATABASE IF IT DOES NOT EXIST
# ==========================================

if not os.path.exists(DATABASE_PATH):
    init_db()

# ==========================================
# USER REGISTRATION API
# ==========================================

@app.route("/api/auth/register", methods=["POST"])
def register():

    # Check that the request contains JSON
    if not request.is_json:
        return jsonify({
            "error": "Request body must be JSON"
        }), 400

    data = request.get_json()

    # Collect registration details
    name = data.get("name")
    email = data.get("email")
    password = data.get("password")

    errors = {}

    # Validate name
    if not isinstance(name, str) or not (2 <= len(name.strip()) <= 60):
        errors["name"] = "Name must be between 2 and 60 characters"

    # Validate email
    if not isinstance(email, str) or not is_valid_email(email):
        errors["email"] = "A valid email address is required"

    # Validate password
    if not isinstance(password, str) or not is_valid_password(password):
        errors["password"] = "Password must be at least 8 characters and contain a letter and a digit"

    if errors:
        return jsonify({
            "error": "Validation failed",
            "details": errors
        }), 400

    # Store email in lowercase
    email = email.strip().lower()
    name = name.strip()

    db = get_db()

    # Check whether the email already exists
    existing_user = db.execute(
        "SELECT id FROM users WHERE email = ?",
        (email,)
    ).fetchone()

    if existing_user:
        return jsonify({
            "error": "Email already registered"
        }), 409

    # Hash the password before saving
    password_hash = generate_password_hash(password)

    # Create customer account
    cursor = db.execute(
        """
        INSERT INTO users (name, email, password_hash, role)
        VALUES (?, ?, ?, 'customer')
        """,
        (name, email, password_hash)
    )

    db.commit()

    user_id = cursor.lastrowid

    # Start a fresh login session
    session.clear()
    session["user_id"] = user_id

    return jsonify({
        "user": {
            "id": user_id,
            "name": name,
            "email": email,
            "role": "customer"
        }
    }), 201
# ==========================================
# USER LOGIN API
# ==========================================

@app.route("/api/auth/login", methods=["POST"])
def login():

    # Check JSON request
    if not request.is_json:
        return jsonify({
            "error": "Request body must be JSON"
        }), 400

    data = request.get_json()

    email = data.get("email")
    password = data.get("password")

    errors = {}

    if not isinstance(email, str) or not is_valid_email(email):
        errors["email"] = "A valid email address is required"

    if not isinstance(password, str) or not password:
        errors["password"] = "Password is required"

    if errors:
        return jsonify({
            "error": "Validation failed",
            "details": errors
        }), 400

    email = email.strip().lower()

    db = get_db()

    # Find user by email
    user = db.execute(
        """
        SELECT id, name, email, password_hash, role
        FROM users
        WHERE email = ?
        """,
        (email,)
    ).fetchone()

    # Use the same error for unknown email and wrong password
    if user is None or not check_password_hash(
        user["password_hash"],
        password
    ):
        return jsonify({
            "error": "Invalid email or password"
        }), 401

    # Create a fresh login session
    session.clear()
    session["user_id"] = user["id"]

    return jsonify({
        "user": {
            "id": user["id"],
            "name": user["name"],
            "email": user["email"],
            "role": user["role"]
        }
    }), 200
    # ==========================================
# USER LOGOUT API
# ==========================================

@app.route("/api/auth/logout", methods=["POST"])
def logout():

    session.clear()

    return jsonify({
        "status": "logged out"
    }), 200
# ==========================================
# CURRENT USER API
# ==========================================

@app.route("/api/auth/me", methods=["GET"])
@login_required
def get_current_user():

    db = get_db()

    user = db.execute(
        """
        SELECT id, name, email, role
        FROM users
        WHERE id = ?
        """,
        (session["user_id"],)
    ).fetchone()

    if user is None:
        session.clear()
        return jsonify({
            "error": "Login required"
        }), 401

    return jsonify({
        "user": dict(user)
    }), 200
# ==========================================
# CREATE BOOKING API
# ==========================================

@app.route("/api/bookings", methods=["POST"])
@login_required
def create_booking():

    # Check JSON request
    if not request.is_json:
        return jsonify({
            "error": "Request body must be JSON"
        }), 400

    data = request.get_json()

    court_id = data.get("court_id")
    play_date = data.get("date")
    start_hour = data.get("start_hour")
    hours = data.get("hours")

    errors = {}

    # Validate court ID
    if type(court_id) is not int or court_id <= 0:
        errors["court_id"] = "A valid court ID is required"

    # Validate date
    try:
        if not isinstance(play_date, str):
            raise ValueError()

        parsed_date = datetime.strptime(play_date, "%Y-%m-%d")

        if parsed_date.strftime("%Y-%m-%d") != play_date:
            raise ValueError()

    except ValueError:
        errors["date"] = "A valid date in YYYY-MM-DD format is required"

    # Validate starting hour
    if type(start_hour) is not int or not (6 <= start_hour <= 21):
        errors["start_hour"] = "Start hour must be between 6 and 21"

    # Validate booking duration
    if type(hours) is not int or not (1 <= hours <= 3):
        errors["hours"] = "Booking duration must be between 1 and 3 hours"

    # Return validation errors
    if errors:
        return jsonify({
            "error": "Validation failed",
            "details": errors
        }), 400

    # Check booking time
    slot_error = pricing.check_slot(start_hour, hours)

    if slot_error:
        return jsonify({
            "error": "Validation failed",
            "details": {
                "slot": slot_error
            }
        }), 400

    db = get_db()

    # Check whether the court exists and is active
    court = db.execute(
        """
        SELECT id, name, price_per_hour
        FROM courts
        WHERE id = ? AND is_active = 1
        """,
        (court_id,)
    ).fetchone()

    if court is None:
        return jsonify({
            "error": "Court not found"
        }), 404

    # Check whether any requested hour is already booked
    existing_booking = db.execute(
        """
        SELECT id
        FROM bookings
        WHERE court_id = ?
          AND play_date = ?
          AND status = 'booked'
          AND start_hour < ?
          AND start_hour + hours > ?
        """,
        (
            court_id,
            play_date,
            start_hour + hours,
            start_hour
        )
    ).fetchone()

    if existing_booking:
        return jsonify({
            "error": "Slot already booked"
        }), 409

    # Calculate amount on the server
    price_details = pricing.quote(
        court["price_per_hour"],
        play_date,
        start_hour,
        hours
    )

    amount = price_details["total"]

    # Save booking
    cursor = db.execute(
        """
        INSERT INTO bookings (
            user_id,
            court_id,
            play_date,
            start_hour,
            hours,
            amount,
            status
        )
        VALUES (?, ?, ?, ?, ?, ?, 'booked')
        """,
        (
            session["user_id"],
            court_id,
            play_date,
            start_hour,
            hours,
            amount
        )
    )

    db.commit()

    booking_id = cursor.lastrowid

    return jsonify({
        "booking": {
            "id": booking_id,
            "user_id": session["user_id"],
            "court_id": court_id,
            "court_name": court["name"],
            "play_date": play_date,
            "start_hour": start_hour,
            "hours": hours,
            "amount": amount,
            "status": "booked"
        }
    }), 201
# ==========================================
# GET MY BOOKINGS API
# ==========================================

@app.route("/api/bookings/mine", methods=["GET"])
@login_required
def get_my_bookings():

    db = get_db()

    bookings = db.execute(
        """
        SELECT
            b.id,
            b.user_id,
            b.court_id,
            c.name AS court_name,
            b.play_date,
            b.start_hour,
            b.hours,
            b.amount,
            b.status
        FROM bookings b
        JOIN courts c ON b.court_id = c.id
        WHERE b.user_id = ?
        ORDER BY b.play_date, b.start_hour
        """,
        (session["user_id"],)
    ).fetchall()

    booking_list = [dict(booking) for booking in bookings]

    return jsonify({
        "count": len(booking_list),
        "bookings": booking_list
    }), 200
# ==========================================
# CANCEL BOOKING API
# ==========================================

@app.route("/api/bookings/<int:booking_id>/cancel", methods=["POST"])
@login_required
def cancel_booking(booking_id):

    db = get_db()

    # Find the booking
    booking = db.execute(
        """
        SELECT *
        FROM bookings
        WHERE id = ?
        """,
        (booking_id,)
    ).fetchone()

    if booking is None:
        return jsonify({
            "error": "Booking not found"
        }), 404

    # Find the logged-in user
    user = db.execute(
        """
        SELECT role
        FROM users
        WHERE id = ?
        """,
        (session["user_id"],)
    ).fetchone()

    # Customers can cancel only their own bookings
    if user is None:
        session.clear()
        return jsonify({
            "error": "Login required"
        }), 401

    if user["role"] != "staff" and booking["user_id"] != session["user_id"]:
        return jsonify({
            "error": "Not your booking"
        }), 403

    # Check whether already cancelled
    if booking["status"] == "cancelled":
        return jsonify({
            "error": "Booking already cancelled"
        }), 409

    # Update booking status
    db.execute(
        """
        UPDATE bookings
        SET status = 'cancelled'
        WHERE id = ?
        """,
        (booking_id,)
    )

    db.commit()

    # Get updated booking
    updated_booking = db.execute(
        """
        SELECT
            b.id,
            b.user_id,
            b.court_id,
            c.name AS court_name,
            b.play_date,
            b.start_hour,
            b.hours,
            b.amount,
            b.status
        FROM bookings b
        JOIN courts c ON b.court_id = c.id
        WHERE b.id = ?
        """,
        (booking_id,)
    ).fetchone()

    return jsonify({
        "booking": dict(updated_booking)
    }), 200
# ==========================================
# STAFF ADMIN BOOKINGS API
# ==========================================

@app.route("/api/admin/bookings", methods=["GET"])
@staff_required
def get_admin_bookings():

    play_date = request.args.get("date")

    # Validate requested date
    try:
        if not play_date:
            raise ValueError()

        parsed_date = datetime.strptime(
            play_date,
            "%Y-%m-%d"
        )

        if parsed_date.strftime("%Y-%m-%d") != play_date:
            raise ValueError()

    except ValueError:
        return jsonify({
            "error": "Validation failed",
            "details": {
                "date": "A valid date in YYYY-MM-DD format is required"
            }
        }), 400

    db = get_db()

    # Get all bookings for the requested date
    bookings = db.execute(
        """
        SELECT
            b.id,
            b.user_id,
            b.court_id,
            c.name AS court_name,
            u.name AS customer_name,
            b.play_date,
            b.start_hour,
            b.hours,
            b.amount,
            b.status
        FROM bookings b
        JOIN courts c ON b.court_id = c.id
        JOIN users u ON b.user_id = u.id
        WHERE b.play_date = ?
        ORDER BY b.court_id, b.start_hour
        """,
        (play_date,)
    ).fetchall()

    booking_list = [dict(booking) for booking in bookings]

    return jsonify({
        "date": play_date,
        "count": len(booking_list),
        "bookings": booking_list
    }), 200
# ==========================================
# 7. HEALTH API
# ==========================================

@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "env": os.environ.get("APP_ENV", "development")
    }), 200


# ==========================================
# 8. GET ALL ACTIVE COURTS
# ==========================================

@app.route("/api/courts", methods=["GET"])
def get_courts():
    db = get_db()

    sport = request.args.get("sport")

    if sport:
        courts = db.execute(
            """
            SELECT id, name, sport, price_per_hour
            FROM courts
            WHERE is_active = 1
              AND LOWER(sport) = LOWER(?)
            ORDER BY id
            """,
            (sport,)
        ).fetchall()

    else:
        courts = db.execute(
            """
            SELECT id, name, sport, price_per_hour
            FROM courts
            WHERE is_active = 1
            ORDER BY id
            """
        ).fetchall()

    court_list = [dict(court) for court in courts]

    return jsonify({
        "count": len(court_list),
        "courts": court_list
    }), 200


# ==========================================
# 9. GET ONE ACTIVE COURT
# ==========================================

@app.route("/api/courts/<int:court_id>", methods=["GET"])
def get_court(court_id):
    db = get_db()

    court = db.execute(
        """
        SELECT id, name, sport, price_per_hour
        FROM courts
        WHERE id = ? AND is_active = 1
        """,
        (court_id,)
    ).fetchone()

    if court is None:
        return jsonify({
            "error": "Court not found"
        }), 404

    return jsonify(dict(court)), 200


# ==========================================
# 10. GET AVAILABLE SLOTS FOR A COURT
# ==========================================

@app.route("/api/courts/<int:court_id>/slots", methods=["GET"])
def get_slots(court_id):
    db = get_db()

    # Check whether court exists and is active
    court = db.execute(
        """
        SELECT id
        FROM courts
        WHERE id = ? AND is_active = 1
        """,
        (court_id,)
    ).fetchone()

    if court is None:
        return jsonify({
            "error": "Court not found"
        }), 404

    # Get requested date
    play_date = request.args.get("date")

    try:
        if not play_date:
            raise ValueError()

        parsed_date = datetime.strptime(
            play_date,
            "%Y-%m-%d"
        )

        # Reject dates that are not exactly YYYY-MM-DD
        if parsed_date.strftime("%Y-%m-%d") != play_date:
            raise ValueError()

    except ValueError:
        return jsonify({
            "error": "Validation failed",
            "details": {
                "date": "A valid date in YYYY-MM-DD format is required"
            }
        }), 400

    # Get existing booked reservations
    bookings = db.execute(
        """
        SELECT start_hour, hours
        FROM bookings
        WHERE court_id = ?
          AND play_date = ?
          AND status = 'booked'
        """,
        (court_id, play_date)
    ).fetchall()

    # Generate 16 hourly slots from 06:00 to 21:00
    slots = []

    for hour in range(6, 22):
        available = True

        for booking in bookings:
            booking_start = booking["start_hour"]
            booking_end = booking_start + booking["hours"]

            if booking_start <= hour < booking_end:
                available = False
                break

        slots.append({
            "hour": hour,
            "available": available
        })

    return jsonify({
        "court_id": court_id,
        "date": play_date,
        "slots": slots
    }), 200


# ==========================================
# 11. START FLASK APPLICATION
# ==========================================

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
