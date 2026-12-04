"""Database layer. One helper API for MySQL and SQLite so the rest of the code is identical."""
import sqlite3
import config

def get_conn():
    if config.DB_BACKEND == "mysql":
        import pymysql
        from pymysql.cursors import DictCursor
        return pymysql.connect(cursorclass=DictCursor, autocommit=False, **config.MYSQL)
    conn = sqlite3.connect(config.SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def _q(sql):
    # Code is written with %s placeholders (MySQL style); SQLite needs ?
    return sql if config.DB_BACKEND == "mysql" else sql.replace("%s", "?")

def query(sql, params=(), one=False):
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(_q(sql), params)
        rows = [dict(r) for r in cur.fetchall()]
        return (rows[0] if rows else None) if one else rows
    finally:
        conn.close()

def execute(sql, params=()):
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(_q(sql), params)
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()

def book_seats(user_id, schedule_id, journey_date, seats, passenger_names):
    """Atomically book seats. A UNIQUE constraint on (schedule, date, seat) among ACTIVE rows
    prevents duplicate bookings even if two users book at the same instant."""
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(_q("SELECT r.fare FROM schedules s JOIN routes r ON r.id=s.route_id WHERE s.id=%s"), (schedule_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError("Schedule not found.")
        fare = float(dict(row)["fare"])
        cur.execute(_q("INSERT INTO bookings (user_id, schedule_id, journey_date, total_fare, status) "
                       "VALUES (%s,%s,%s,%s,'CONFIRMED')"), (user_id, schedule_id, journey_date, fare * len(seats)))
        bid = cur.lastrowid
        try:
            for seat, name in zip(seats, passenger_names):
                cur.execute(_q("INSERT INTO booked_seats (booking_id, schedule_id, journey_date, seat_no, passenger_name, active) "
                               "VALUES (%s,%s,%s,%s,%s,1)"), (bid, schedule_id, journey_date, seat, name))
        except Exception as exc:
            conn.rollback()
            raise ValueError("One of those seats was just booked by someone else. Please choose again.") from exc
        conn.commit()
        return bid
    finally:
        conn.close()

def taken_seats(schedule_id, journey_date):
    rows = query("SELECT seat_no FROM booked_seats WHERE schedule_id=%s AND journey_date=%s AND active=1",
                 (schedule_id, str(journey_date)))
    return sorted(r["seat_no"] for r in rows)

def cancel_booking(booking_id, user_id):
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(_q("SELECT status FROM bookings WHERE id=%s AND user_id=%s"), (booking_id, user_id))
        row = cur.fetchone()
        if not row or dict(row)["status"] != "CONFIRMED":
            return False
        cur.execute(_q("UPDATE bookings SET status='CANCELLED' WHERE id=%s"), (booking_id,))
        cur.execute(_q("UPDATE booked_seats SET active=0 WHERE booking_id=%s"), (booking_id,))
        conn.commit()
        return True
    finally:
        conn.close()
