
import os
import sqlite3
from pathlib import Path
from datetime import datetime

from flask import Flask, g, jsonify, request
from werkzeug.security import generate_password_hash


# ==========================================
# 1. CREATE FLASK APPLICATION
# ==========================================

app = Flask(__name__)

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
