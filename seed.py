"""Creates the SQLite test database (DB_BACKEND=sqlite) and loads sample data + demo users.
For MySQL, import schema.sql and sample_data.sql instead, then run:  python seed.py --users"""
import os, re, sys
import config, db
from werkzeug.security import generate_password_hash

SQLITE_SCHEMA = """
CREATE TABLE users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE,
 phone TEXT NOT NULL, password_hash TEXT NOT NULL, is_admin INTEGER NOT NULL DEFAULT 0, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE routes (id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT NOT NULL, destination TEXT NOT NULL,
 distance_km INTEGER NOT NULL, fare REAL NOT NULL, UNIQUE(source,destination));
CREATE TABLE buses (id INTEGER PRIMARY KEY AUTOINCREMENT, bus_name TEXT NOT NULL, bus_number TEXT NOT NULL UNIQUE,
 bus_type TEXT NOT NULL, total_seats INTEGER NOT NULL DEFAULT 40);
CREATE TABLE schedules (id INTEGER PRIMARY KEY AUTOINCREMENT, bus_id INTEGER NOT NULL REFERENCES buses(id),
 route_id INTEGER NOT NULL REFERENCES routes(id), departure_time TEXT NOT NULL, arrival_time TEXT NOT NULL);
CREATE TABLE bookings (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id),
 schedule_id INTEGER NOT NULL REFERENCES schedules(id), journey_date TEXT NOT NULL, total_fare REAL NOT NULL,
 status TEXT NOT NULL DEFAULT 'CONFIRMED', booked_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE booked_seats (id INTEGER PRIMARY KEY AUTOINCREMENT, booking_id INTEGER NOT NULL REFERENCES bookings(id),
 schedule_id INTEGER NOT NULL, journey_date TEXT NOT NULL, seat_no INTEGER NOT NULL, passenger_name TEXT NOT NULL,
 active INTEGER NOT NULL DEFAULT 1);
CREATE UNIQUE INDEX uq_seat ON booked_seats(schedule_id, journey_date, seat_no) WHERE active=1;
"""

def run_sample_sql(conn):
    text = open(os.path.join(os.path.dirname(__file__), "sample_data.sql")).read()
    text = re.sub(r"^USE .*?;\s*", "", text, flags=re.M)
    cur = conn.cursor()
    for stmt in [s.strip() for s in text.split(";") if s.strip()]:
        cur.execute(stmt)
    conn.commit()

def add_demo_users():
    for name, email, phone, pw, admin in [("Admin", "admin@busbot.local", "9000000000", "Admin@123", 1),
                                          ("Sathish V", "sathish@example.com", "9876543210", "Pass@123", 0)]:
        if not db.query("SELECT id FROM users WHERE email=%s", (email,), one=True):
            db.execute("INSERT INTO users (name,email,phone,password_hash,is_admin) VALUES (%s,%s,%s,%s,%s)",
                       (name, email, phone, generate_password_hash(pw), admin))

if __name__ == "__main__":
    if config.DB_BACKEND == "sqlite":
        if os.path.exists(config.SQLITE_PATH):
            os.remove(config.SQLITE_PATH)
        conn = db.get_conn()
        conn.executescript(SQLITE_SCHEMA)
        run_sample_sql(conn)
        conn.close()
        print("SQLite test database created.")
    add_demo_users()
    print("Demo users ready: admin@busbot.local / Admin@123 , sathish@example.com / Pass@123")
