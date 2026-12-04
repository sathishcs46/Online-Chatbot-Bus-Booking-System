"""Flask application: auth, chatbot API, booking history, ticket page, admin dashboard."""
import re
from functools import wraps
from datetime import date
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from werkzeug.security import generate_password_hash, check_password_hash
import config, db, chatbot

app = Flask(__name__)
app.secret_key = config.SECRET_KEY
CONTEXTS = {}  # per-user chatbot state (kept in memory; fine for a local demo)

def current_user():
    uid = session.get("uid")
    return db.query("SELECT id,name,email,is_admin FROM users WHERE id=%s", (uid,), one=True) if uid else None

def login_required(f):
    @wraps(f)
    def w(*a, **k):
        if not current_user():
            return redirect(url_for("login"))
        return f(*a, **k)
    return w

def admin_required(f):
    @wraps(f)
    def w(*a, **k):
        u = current_user()
        if not u or not u["is_admin"]:
            return redirect(url_for("login"))
        return f(*a, **k)
    return w

@app.route("/")
def home():
    return render_template("home.html", user=current_user())

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name, email = request.form["name"].strip(), request.form["email"].strip().lower()
        phone, pw = request.form["phone"].strip(), request.form["password"]
        if not re.fullmatch(r"[A-Za-z .]{2,60}", name):
            flash("Enter a valid name.")
        elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            flash("Enter a valid email address.")
        elif not re.fullmatch(r"[6-9]\d{9}", phone):
            flash("Enter a valid 10-digit mobile number.")
        elif len(pw) < 6:
            flash("Password must have at least 6 characters.")
        elif db.query("SELECT id FROM users WHERE email=%s", (email,), one=True):
            flash("Email already registered.")
        else:
            db.execute("INSERT INTO users (name,email,phone,password_hash) VALUES (%s,%s,%s,%s)",
                       (name, email, phone, generate_password_hash(pw)))
            flash("Registration successful. Please log in.")
            return redirect(url_for("login"))
    return render_template("register.html", user=None)

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = db.query("SELECT * FROM users WHERE email=%s", (request.form["email"].strip().lower(),), one=True)
        if u and check_password_hash(u["password_hash"], request.form["password"]):
            session["uid"] = u["id"]
            return redirect(url_for("admin") if u["is_admin"] else url_for("chat"))
        flash("Invalid email or password.")
    return render_template("login.html", user=None)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

@app.route("/chat")
@login_required
def chat():
    return render_template("chat.html", user=current_user())

@app.route("/api/chat", methods=["POST"])
@login_required
def api_chat():
    u = current_user()
    msg = (request.get_json(silent=True) or {}).get("message", "")
    ctx = CONTEXTS.setdefault(u["id"], {})
    reply, ctx = chatbot.handle(msg, ctx, u)
    CONTEXTS[u["id"]] = ctx
    return jsonify(reply=reply)

@app.route("/bookings")
@login_required
def bookings():
    u = current_user()
    rows = db.query(
        "SELECT b.id,b.journey_date,b.status,b.total_fare,r.source,r.destination,s.departure_time "
        "FROM bookings b JOIN schedules s ON s.id=b.schedule_id JOIN routes r ON r.id=s.route_id "
        "WHERE b.user_id=%s ORDER BY b.id DESC", (u["id"],))
    return render_template("bookings.html", user=u, rows=rows)

@app.route("/cancel/<int:bid>", methods=["POST"])
@login_required
def cancel(bid):
    flash("Ticket cancelled." if db.cancel_booking(bid, current_user()["id"]) else "Could not cancel.")
    return redirect(url_for("bookings"))

@app.route("/ticket/<int:bid>")
@login_required
def ticket(bid):
    u = current_user()
    b = db.query(
        "SELECT b.*, r.source, r.destination, s.departure_time, s.arrival_time, bu.bus_name, bu.bus_type, bu.bus_number "
        "FROM bookings b JOIN schedules s ON s.id=b.schedule_id JOIN routes r ON r.id=s.route_id "
        "JOIN buses bu ON bu.id=s.bus_id WHERE b.id=%s AND b.user_id=%s", (bid, u["id"]), one=True)
    if not b:
        return "Ticket not found", 404
    seats = db.query("SELECT seat_no, passenger_name FROM booked_seats WHERE booking_id=%s ORDER BY seat_no", (bid,))
    return render_template("ticket.html", user=u, b=b, seats=seats)

@app.route("/admin", methods=["GET", "POST"])
@admin_required
def admin():
    if request.method == "POST":
        f = request.form
        try:
            if f["kind"] == "route":
                db.execute("INSERT INTO routes (source,destination,distance_km,fare) VALUES (%s,%s,%s,%s)",
                           (f["source"].strip().title(), f["destination"].strip().title(), int(f["distance"]), float(f["fare"])))
            elif f["kind"] == "bus":
                db.execute("INSERT INTO buses (bus_name,bus_number,bus_type,total_seats) VALUES (%s,%s,%s,40)",
                           (f["bus_name"].strip(), f["bus_number"].strip().upper(), f["bus_type"]))
            elif f["kind"] == "schedule":
                db.execute("INSERT INTO schedules (bus_id,route_id,departure_time,arrival_time) VALUES (%s,%s,%s,%s)",
                           (int(f["bus_id"]), int(f["route_id"]), f["dep"] + ":00", f["arr"] + ":00"))
            flash("Saved successfully.")
        except Exception:
            flash("Could not save (duplicate or invalid data).")
        return redirect(url_for("admin"))
    stats = {
        "users": db.query("SELECT COUNT(*) c FROM users WHERE is_admin=0", one=True)["c"],
        "buses": db.query("SELECT COUNT(*) c FROM buses", one=True)["c"],
        "routes": db.query("SELECT COUNT(*) c FROM routes", one=True)["c"],
        "bookings": db.query("SELECT COUNT(*) c FROM bookings WHERE status='CONFIRMED'", one=True)["c"],
    }
    return render_template("admin.html", user=current_user(), stats=stats,
                           routes=db.query("SELECT * FROM routes ORDER BY id"),
                           buses=db.query("SELECT * FROM buses ORDER BY id"),
                           recent=db.query("SELECT b.id,u.name,b.journey_date,b.status,b.total_fare FROM bookings b "
                                           "JOIN users u ON u.id=b.user_id ORDER BY b.id DESC LIMIT 8"))

if __name__ == "__main__":
    app.run(debug=True)
