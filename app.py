from flask import Flask, request, redirect
import sqlite3
import os

app = Flask(__name__)

# Database path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, "patients.db")

# Initialize database
def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER,
            session_type TEXT,
            duration INTEGER,
            income REAL,
            FOREIGN KEY(patient_id) REFERENCES patients(id)
        )
    """)
    conn.commit()
    conn.close()

init_db()

# Home route: show patients and total income
@app.route("/")
def home():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM patients")
    patients = c.fetchall()
    c.execute("SELECT SUM(income) FROM sessions")
    total_income = c.fetchone()[0] or 0
    conn.close()

    html = "<h1>Super Physio Dashboard</h1>"
    html += f"<p>Total income: ${total_income:.2f}</p>"
    html += "<h2>Patients:</h2><ul>"
    for p in patients:
        html += f"<li>{p[1]}</li>"
    html += "</ul>"
    html += "<p><a href='/add_patient'>Add Patient</a> | <a href='/add_session'>Add Session</a> | <a href='/sessions'>View Sessions</a></p>"
    return html

# Add patient
@app.route("/add_patient", methods=["GET", "POST"])
def add_patient():
    if request.method == "POST":
        name = request.form["name"]
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("INSERT INTO patients (name) VALUES (?)", (name,))
        conn.commit()
        conn.close()
        return redirect("/")
    return """
        <h1>Add Patient</h1>
        <form method="POST">
            Name: <input type="text" name="name" required><br>
            <button type="submit">Add</button>
        </form>
        <p><a href="/">Back</a></p>
    """

# Add session
@app.route("/add_session", methods=["GET", "POST"])
def add_session():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM patients")
    patients = c.fetchall()
    conn.close()

    if request.method == "POST":
        patient_id = int(request.form["patient_id"])
        session_type = request.form["session_type"]
        duration = int(request.form["duration"])
        income = 50 * 0.45 if session_type in ["hospital", "outpatient"] else 50

        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("INSERT INTO sessions (patient_id, session_type, duration, income) VALUES (?,?,?,?)",
                  (patient_id, session_type, duration, income))
        conn.commit()
        conn.close()
        return redirect("/sessions")

    html = "<h1>Add Session</h1>"
    html += "<form method='POST'>"
    html += "Patient: <select name='patient_id'>"
    for p in patients:
        html += f"<option value='{p[0]}'>{p[1]}</option>"
    html += "</select><br>"
    html += "Type: <select name='session_type'>"
    html += "<option value='hospital'>Hospital (45%)</option>"
    html += "<option value='outpatient'>Outpatient (45%)</option>"
    html += "<option value='home'>Home Visit (100%)</option>"
    html += "</select><br>"
    html += "Duration (minutes): <input type='number' name='duration' required><br>"
    html += "<button type='submit'>Add Session</button>"
    html += "</form>"
    html += "<p><a href='/'>Back</a></p>"
    return html

# View sessions
@app.route("/sessions")
def sessions():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        SELECT s.id, p.name, s.session_type, s.duration, s.income
        FROM sessions s JOIN patients p ON s.patient_id = p.id
    """)
    all_sessions = c.fetchall()
    conn.close()

    html = "<h1>All Sessions</h1>"
    html += "<table border='1'><tr><th>ID</th><th>Patient</th><th>Type</th><th>Duration</th><th>Income</th></tr>"
    for s in all_sessions:
        html += f"<tr><td>{s[0]}</td><td>{s[1]}</td><td>{s[2]}</td><td>{s[3]}</td><td>{s[4]:.2f}</td></tr>"
    html += "</table>"
    html += "<p><a href='/'>Back</a></p>"
    return html

if __name__ == "__main__":
    app.run(debug=True)
