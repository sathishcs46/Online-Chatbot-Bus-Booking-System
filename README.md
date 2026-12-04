# Online Chatbot Bus Booking System (TCMAPY1521)

Flask + MySQL + rule-based NLP chatbot. Runs fully on a laptop; no paid services. **Online payment is NOT implemented** (fare is "pay at boarding").

## Requirements
Python 3.10+, MySQL Server 8+ (MySQL Workbench optional), VS Code. Internet is needed only for the Bootstrap CDN (a small offline fallback style is included).

## Run with MySQL (the intended setup)
1. Open a terminal in the project folder and create a virtual environment:
   `python -m venv venv` then `venv\Scripts\activate` (Windows) or `source venv/bin/activate` (Mac/Linux)
2. `pip install -r requirements.txt`
3. Import the database: `mysql -u root -p < database.sql` (this creates the `busbot` database, tables and sample buses/routes).
4. Set your MySQL password (Windows: `set MYSQL_PASSWORD=yourpassword`; Mac/Linux: `export MYSQL_PASSWORD=yourpassword`).
5. Create the demo accounts: `python seed.py`
6. Start the app: `python app.py` and open http://127.0.0.1:5000

Demo logins: user `sathish@example.com` / `Pass@123`; admin `admin@busbot.local` / `Admin@123`.

## Test mode (SQLite, no MySQL needed)
`DB_BACKEND=sqlite python seed.py` then `DB_BACKEND=sqlite python app.py` (on Windows use `set DB_BACKEND=sqlite`). Used only for testing; MySQL is the real database.

## Automated tests
`DB_BACKEND=sqlite python -m unittest tests.test_app -v` (14 tests).

## Files
`app.py` routes | `chatbot.py` NLP + dialogue | `db.py` database helpers | `schema.sql`, `sample_data.sql` (combined in `database.sql`) | `templates/`, `static/` frontend | `screenshots/` | `tests/`

## Sample conversation
You: Hi, I want to book a bus -> Bot asks for cities
You: I want to travel from Chennai to Madurai -> Bot asks for date
You: tomorrow -> Bot lists buses with time, fare, free seats
You: 1 -> Bot asks number of seats; You: two -> seat map; You: 12 13 -> summary; You: yes -> ticket number
You: Show my booking details / I want to cancel my ticket / Thank you
