from flask import Flask, request, redirect, session
import sqlite3
import os
from datetime import date

app = Flask(__name__)
app.secret_key = "supersecretkey"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, "physio_app.db")

# ------------------- Initialize Database -------------------
def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    # Users table
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)
    # Patients table
    c.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL
        )
    """)
    # Sessions table (current day)
    c.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER,
            session_type TEXT,
            duration INTEGER,
            income REAL,
            date TEXT,
            FOREIGN KEY(patient_id) REFERENCES patients(id)
        )
    """)
    # Daily totals
    c.execute("""
        CREATE TABLE IF NOT EXISTS daily_totals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            total_income REAL
        )
    """)
    # Add default user if none exists
    c.execute("SELECT * FROM users")
    if not c.fetchall():
        c.execute("INSERT INTO users (username, password) VALUES (?,?)", ("admin", "1234"))
    conn.commit()
    conn.close()

init_db()

# ------------------- Helper Functions -------------------
def check_login():
    return "username" in session

def calculate_income(session_type):
    if session_type in ["hospital", "outpatient"]:
        return 50 * 0.45
    elif session_type == "home":
        return 50
    return 0

# ------------------- Routes -------------------

# Registration
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        try:
            c.execute("INSERT INTO users (username, password) VALUES (?,?)", (username, password))
            conn.commit()
            conn.close()
            return "<p>Registration successful. <a href='/login'>Login here</a></p>"
        except sqlite3.IntegrityError:
            conn.close()
            return "<p>Username already exists. <a href='/register'>Try again</a></p>"
    return """
        <h2>Register</h2>
        <form method='POST'>
            Username: <input type='text' name='username' required><br>
            Password: <input type='password' name='password' required><br>
            <button type='submit'>Register</button>
        </form>
        <p><a href='/login'>Back to Login</a></p>
    """

# Login
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = request.form["username"]
        p = request.form["password"]
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?", (u, p))
        user = c.fetchone()
        conn.close()
        if user:
            session["username"] = u
            return redirect("/")
        return "<p>Invalid credentials. <a href='/login'>Try again</a></p>"
    return """
        <h2>Login</h2>
        <form method='POST'>
            Username: <input type='text' name='username' required><br>
            Password: <input type='password' name='password' required><br>
            <button type='submit'>Login</button>
        </form>
        <p><a href='/register'>Register here</a></p>
    """

# Logout
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

# Dashboard
@app.route("/")
def home():
    if not check_login():
        return redirect("/login")
    
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    today = str(date.today())
    c.execute("SELECT SUM(income) FROM sessions WHERE date=?", (today,))
    daily_income = c.fetchone()[0] or 0
    c.execute("SELECT SUM(total_income) FROM daily_totals")
    month_income = c.fetchone()[0] or 0
    c.execute("SELECT * FROM patients")
    patients = c.fetchall()
    conn.close()

    html = f"<h1>Dashboard</h1>"
    html += f"<p>Daily Income: ${daily_income:.2f}</p>"
    html += f"<p>Month-to-Date Total: ${month_income + daily_income:.2f}</p>"
    html += "<h2>Patients:</h2><ul>"
    for p in patients:
        html += f"<li>{p[1]}</li>"
    html += "</ul>"
    html += "<p><a href='/add_patient'>Add Patient</a> | <a href='/add_session'>Add Session</a> | <a href='/end_day'>End Day</a> | <a href='/logout'>Logout</a></p>"
    return html

# Add Patient
@app.route("/add_patient", methods=["GET", "POST"])
def add_patient():
    if not check_login():
        return redirect("/login")
    if request.method == "POST":
        name = request.form["name"]
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("INSERT INTO patients (name) VALUES (?)", (name,))
        conn.commit()
        conn.close()
        return redirect("/")
    return """
        <h2>Add Patient</h2>
        <form method='POST'>
            Name: <input type='text' name='name' required><br>
            <button type='submit'>Add Patient</button>
        </form>
        <p><a href='/'>Back</a></p>
    """

# Add Session
@app.route("/add_session", methods=["GET", "POST"])
def add_session():
    if not check_login():
        return redirect("/login")
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM patients")
    patients = c.fetchall()
    conn.close()

    if request.method == "POST":
        patient_id = int(request.form["patient_id"])
        session_type = request.form["session_type"]
        duration = int(request.form["duration"])
        income = calculate_income(session_type)
        today = str(date.today())

        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("INSERT INTO sessions (patient_id, session_type, duration, income, date) VALUES (?,?,?,?,?)",
                  (patient_id, session_type, duration, income, today))
        conn.commit()
        conn.close()
        return redirect("/")

    html = "<h2>Add Session</h2><form method='POST'>"
    html += "Patient: <select name='patient_id'>"
    for p in patients:
        html += f"<option value='{p[0]}'>{p[1]}</option>"
    html += "</select><br>"
    html += "Session Type: <select name='session_type'>"
    html += "<option value='hospital'>Hospital (45%)</option>"
    html += "<option value='outpatient'>Outpatient (45%)</option>"
    html += "<option value='home'>Home Visit (100%)</option>"
    html += "</select><br>"
    html += "Duration (minutes): <input type='number' name='duration' required><br>"
    html += "<button type='submit'>Add Session</button></form>"
    html += "<p><a href='/'>Back</a></p>"
    return html

# End of Day
@app.route("/end_day")
def end_day():
    if not check_login():
        return redirect("/login")
    today = str(date.today())
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT SUM(income) FROM sessions WHERE date=?", (today,))
    total_income = c.fetchone()[0] or 0
    # Save total
    c.execute("INSERT INTO daily_totals (date, total_income) VALUES (?,?)", (today, total_income))
    # Clear today's sessions
    c.execute("DELETE FROM sessions WHERE date=?", (today,))
    conn.commit()
    conn.close()
    return f"<p>Day ended. Total income: ${total_income:.2f}</p><p><a href='/'>Back to Dashboard</a></p>"


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))  # Use Render's assigned port, default to 5000 locally
    app.run(host="localhost", port=port)

