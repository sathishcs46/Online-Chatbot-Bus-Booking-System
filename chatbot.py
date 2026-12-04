"""Rule-based NLP chatbot (standard library only). Steps: normalise -> tokenise -> intent
detection by keyword scoring -> entity extraction (cities, date, numbers) -> dialogue state machine."""
import re
import difflib
from datetime import date, timedelta
import db

NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
INTENTS = {
    "thanks": ["thank", "thanks", "thank you"],
    "bye": ["bye", "goodbye"],
    "cancel_ticket": ["cancel"],
    "my_bookings": ["my booking", "booking details", "booking history", "my ticket", "my tickets", "show booking"],
    "timings": ["timing", "timings", "time", "depart", "schedule"],
    "price": ["price", "fare", "cost", "how much"],
    "availability": ["available", "availability", "seats available", "seat available"],
    "show_buses": ["show bus", "buses", "list bus", "available bus"],
    "book": ["book", "ticket", "travel", "reserve", "go to"],
    "help": ["help", "what can you do"],
    "greet": ["hi", "hello", "hey", "good morning", "good evening"],
}

def tokens(text):
    return re.findall(r"[a-z0-9\-/]+", text.lower())

def cities():
    rows = db.query("SELECT source AS c FROM routes UNION SELECT destination FROM routes")
    return [r["c"] for r in rows]

def find_cities(text):
    """Return cities in the order they appear; fuzzy matching tolerates spelling mistakes."""
    known = {c.lower(): c for c in cities()}
    found = []
    for tok in tokens(text):
        if len(tok) < 4:
            continue
        m = difflib.get_close_matches(tok, known.keys(), n=1, cutoff=0.78)
        if m and known[m[0]] not in found:
            found.append(known[m[0]])
    return found

def parse_date(text):
    t = text.lower()
    if "today" in t:
        return date.today()
    if "tomorrow" in t:
        return date.today() + timedelta(days=1)
    m = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", t)
    try:
        if m:
            return date(int(m[1]), int(m[2]), int(m[3]))
        m = re.search(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", t)
        if m:
            return date(int(m[3]), int(m[2]), int(m[1]))
    except ValueError:
        return "invalid"
    return None

def check_date(d):
    if d == "invalid":
        return "That is not a valid date. Please use YYYY-MM-DD, e.g. 2026-12-05."
    if d < date.today():
        return "That date is in the past. Please choose today or a future date."
    if d > date.today() + timedelta(days=60):
        return "Bookings open only 60 days ahead. Please pick an earlier date."
    return None

def detect_intent(text):
    t = text.lower()
    best, score = None, 0
    for intent, keys in INTENTS.items():
        toks = set(tokens(t))
        s = sum(1 for k in keys if (k in t if " " in k else k in toks))
        if s > score:
            best, score = intent, s
    return best

def get_number(text):
    for tok in tokens(text):
        if tok in NUMBER_WORDS:
            return NUMBER_WORDS[tok]
    m = re.search(r"\b(\d)\s*(?:seat|ticket|passenger)", text.lower())
    return int(m[1]) if m else None

def fmt_t(t):
    return str(t)[:5]

def search_buses(src, dst, d):
    rows = db.query(
        "SELECT s.id sid, b.bus_name, b.bus_type, b.total_seats, s.departure_time dep, s.arrival_time arr, r.fare "
        "FROM schedules s JOIN buses b ON b.id=s.bus_id JOIN routes r ON r.id=s.route_id "
        "WHERE r.source=%s AND r.destination=%s ORDER BY s.departure_time", (src, dst))
    for r in rows:
        r["free"] = r["total_seats"] - len(db.taken_seats(r["sid"], d))
    return rows

def bus_table(rows):
    out = ["<table class='table table-sm bot-table'><tr><th>#</th><th>Bus</th><th>Type</th><th>Dep</th><th>Arr</th><th>Fare</th><th>Seats</th></tr>"]
    for i, r in enumerate(rows, 1):
        out.append(f"<tr><td>{i}</td><td>{r['bus_name']}</td><td>{r['bus_type']}</td><td>{fmt_t(r['dep'])}</td>"
                   f"<td>{fmt_t(r['arr'])}</td><td>₹{float(r['fare']):.0f}</td><td>{r['free']}</td></tr>")
    out.append("</table>")
    return "".join(out)

def seat_map(taken, total=40):
    cells = "".join(f"<span class='seat {'taken' if n in taken else 'free'}'>{n}</span>" for n in range(1, total + 1))
    return f"<div class='seatmap'>{cells}</div><small>Grey = booked, green = free.</small><br>"

def reset(ctx):
    for k in ("src", "dst", "date", "buses", "sched", "nseats", "step"):
        ctx.pop(k, None)

def next_prompt(ctx):
    if not ctx.get("src") or not ctx.get("dst"):
        return "Which cities? Tell me like: <b>from Chennai to Madurai</b>."
    if not ctx.get("date"):
        return f"Route: <b>{ctx['src']} → {ctx['dst']}</b>. On which date do you want to travel? (e.g. <b>tomorrow</b> or <b>2026-12-05</b>)"
    if not ctx.get("sched"):
        rows = search_buses(ctx["src"], ctx["dst"], ctx["date"])
        if not rows:
            reset(ctx)
            return "Sorry, no buses run on that route. Try another route."
        ctx["buses"] = [r["sid"] for r in rows]
        ctx["step"] = "pick_bus"
        return (f"Buses for <b>{ctx['src']} → {ctx['dst']}</b> on {ctx['date']}:" + bus_table(rows) +
                "Type the bus number (1, 2, ...) to select a bus.")
    if not ctx.get("nseats"):
        ctx["step"] = "nseats"
        return "How many seats do you need? (1 to 6)"
    taken = db.taken_seats(ctx["sched"], ctx["date"])
    ctx["step"] = "pick_seats"
    return (seat_map(taken) + f"Type {ctx['nseats']} seat number(s), e.g. <b>5 6</b>.")

def handle(message, ctx, user):
    """Return (reply_html, ctx). `user` is a dict or None."""
    text = message.strip()
    low = text.lower()
    if not text:
        return "Please type a message.", ctx
    if len(text) > 300:
        return "Your message is too long. Please keep it short.", ctx

    step = ctx.get("step")
    # ----- step-based answers -----
    if step == "pick_bus" and re.fullmatch(r"\d+", low):
        i = int(low)
        if 1 <= i <= len(ctx["buses"]):
            ctx["sched"] = ctx["buses"][i - 1]
            return next_prompt(ctx), ctx
        return "Please choose a valid bus number from the list.", ctx
    if step == "nseats":
        n = get_number(text) or (int(low) if re.fullmatch(r"\d", low) else None)
        if n and 1 <= n <= 6:
            ctx["nseats"] = n
            return next_prompt(ctx), ctx
        return "Please enter a number of seats between 1 and 6.", ctx
    if step == "pick_seats":
        nums = [int(x) for x in re.findall(r"\d+", low)]
        taken = db.taken_seats(ctx["sched"], ctx["date"])
        if len(nums) != ctx["nseats"] or len(set(nums)) != len(nums):
            return f"Please give exactly {ctx['nseats']} different seat numbers.", ctx
        if any(n < 1 or n > 40 for n in nums):
            return "Seat numbers must be between 1 and 40.", ctx
        if any(n in taken for n in nums):
            return "Some of those seats are already booked. Please choose free seats." + seat_map(taken), ctx
        ctx["chosen"] = nums
        ctx["step"] = "confirm"
        fare = float(db.query("SELECT r.fare FROM schedules s JOIN routes r ON r.id=s.route_id WHERE s.id=%s",
                              (ctx["sched"],), one=True)["fare"])
        return (f"Seats <b>{', '.join(map(str, nums))}</b> on {ctx['date']}. Total fare: <b>₹{fare * len(nums):.0f}</b> "
                "(pay at boarding; online payment is not implemented). Type <b>yes</b> to confirm or <b>no</b> to cancel."), ctx
    if step == "confirm":
        if low in ("yes", "y", "confirm", "ok"):
            try:
                bid = db.book_seats(user["id"], ctx["sched"], str(ctx["date"]), ctx["chosen"],
                                    [user["name"]] * len(ctx["chosen"]))
            except ValueError as e:
                ctx["step"] = "pick_seats"
                return str(e) + seat_map(db.taken_seats(ctx["sched"], ctx["date"])), ctx
            reset(ctx); ctx.pop("chosen", None)
            return (f"✅ Booking confirmed! Your ticket number is <b>#{bid}</b>. "
                    f"<a href='/ticket/{bid}' target='_blank'>View / print ticket</a>"), ctx
        if low in ("no", "n"):
            reset(ctx); ctx.pop("chosen", None)
            return "Okay, booking cancelled. Anything else?", ctx
        return "Please type yes or no.", ctx
    if step == "cancel_pick" and re.fullmatch(r"#?\d+", low):
        ok = db.cancel_booking(int(low.lstrip("#")), user["id"])
        ctx.pop("step", None)
        return ("Ticket cancelled and seats released." if ok else
                "I could not cancel that ticket (wrong number or already cancelled)."), ctx

    # ----- free-text understanding -----
    intent = detect_intent(text)
    cs = find_cities(text)
    d = parse_date(text)
    n = get_number(text)

    if intent == "thanks":
        return "You're welcome! Have a safe journey. 🚌", ctx
    if intent == "bye":
        return "Goodbye! Happy travelling.", ctx
    if intent == "help":
        return ("I can search buses, show timings, fares and seat availability, book seats, show your bookings "
                "and cancel tickets. Try: <i>I want to travel from Chennai to Madurai</i>."), ctx
    if intent == "greet" and not cs:
        return "Hello! 👋 I am BusBot. Where would you like to travel? (e.g. <i>from Chennai to Madurai</i>)", ctx

    if intent == "my_bookings":
        if not user:
            return "Please log in first.", ctx
        rows = db.query("SELECT b.id, b.journey_date, b.status, b.total_fare, r.source, r.destination "
                        "FROM bookings b JOIN schedules s ON s.id=b.schedule_id JOIN routes r ON r.id=s.route_id "
                        "WHERE b.user_id=%s ORDER BY b.id DESC LIMIT 10", (user["id"],))
        if not rows:
            return "You have no bookings yet.", ctx
        t = "<table class='table table-sm bot-table'><tr><th>Ticket</th><th>Route</th><th>Date</th><th>Fare</th><th>Status</th></tr>"
        for r in rows:
            t += (f"<tr><td>#{r['id']}</td><td>{r['source']} → {r['destination']}</td><td>{r['journey_date']}</td>"
                  f"<td>₹{float(r['total_fare']):.0f}</td><td>{r['status']}</td></tr>")
        return "Your recent bookings:" + t + "</table>", ctx
    if intent == "cancel_ticket":
        if not user:
            return "Please log in first.", ctx
        m = re.search(r"#?(\d+)", low)
        if m:
            ok = db.cancel_booking(int(m[1]), user["id"])
            return ("Ticket cancelled and seats released." if ok else
                    "I could not cancel that ticket (wrong number or already cancelled)."), ctx
        ctx["step"] = "cancel_pick"
        return "Which ticket number do you want to cancel? (say <i>show my bookings</i> to see them)", ctx

    # collect entities into the context
    if len(cs) >= 2:
        ctx["src"], ctx["dst"] = cs[0], cs[1]
        ctx.pop("sched", None)
    elif len(cs) == 1 and ctx.get("src") is None:
        ctx["src"] = cs[0]
    elif len(cs) == 1 and ctx.get("dst") is None and cs[0] != ctx.get("src"):
        ctx["dst"] = cs[0]
    if d is not None:
        err = check_date(d)
        if err:
            return err, ctx
        ctx["date"] = d
        ctx.pop("sched", None)
    if n and ctx.get("sched") and intent == "book":
        ctx["nseats"] = min(max(n, 1), 6)

    if intent in ("price", "timings", "availability", "show_buses") and ctx.get("src") and ctx.get("dst"):
        rows = search_buses(ctx["src"], ctx["dst"], ctx.get("date") or date.today())
        label = {"price": "Fares", "timings": "Timings", "availability": "Seat availability"}.get(intent, "Available buses")
        return f"{label} for {ctx['src']} → {ctx['dst']}:" + bus_table(rows), ctx
    if intent in ("book", "show_buses", "price", "timings", "availability") or cs or d is not None:
        if not user:
            return "Please log in to book tickets.", ctx
        return next_prompt(ctx), ctx
    return "Sorry, I did not understand that. Type <b>help</b> to see what I can do.", ctx
