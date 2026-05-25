from flask import Flask, render_template, request, redirect
import os
import pytesseract
from PIL import Image
import sqlite3
import schedule
import time
from datetime import datetime
from threading import Thread

app = Flask(__name__)
# CHECK REMINDERS
def check_reminders():

    while True:

        current_time = time.strftime("%H:%M")

        conn = sqlite3.connect('database.db')

        cursor = conn.cursor()

        cursor.execute(
            'SELECT medicine_name FROM reminders WHERE reminder_time=?',
            (current_time,)
        )

        reminders = cursor.fetchall()

        for reminder in reminders:

            print(
                f"\n🔔 TAKE MEDICINE: {reminder[0]} NOW!\n"
            )

        conn.close()

        time.sleep(60)
# CHECK APPOINTMENTS
def check_appointments():

    shown_alerts = set()

    while True:

        today = datetime.now().strftime(
            "%Y-%m-%d"
        )

        current_time = time.strftime(
            "%H:%M"
        )

        conn = sqlite3.connect(
            'database.db'
        )

        cursor = conn.cursor()

        cursor.execute(
            '''
            SELECT doctor_name
            FROM appointments

            WHERE appointment_date=?
            AND appointment_time=?
            ''',

            (
                today,
                current_time
            )
        )

        appointments = cursor.fetchall()

        for appointment in appointments:

            alert_key = (
                appointment[0],
                today,
                current_time
            )

            if alert_key not in shown_alerts:

                print(
                    f"\n📅 APPOINTMENT ALERT: "
                    f"{appointment[0]} NOW!\n"
                )

                shown_alerts.add(
                    alert_key
                )

        conn.close()

        time.sleep(60)
UPLOAD_FOLDER = 'uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# CREATE DATABASE
conn = sqlite3.connect('database.db')

cursor = conn.cursor()

cursor.execute('''
CREATE TABLE IF NOT EXISTS prescriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    extracted_text TEXT
)
''')
cursor.execute('''
CREATE TABLE IF NOT EXISTS reminders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    medicine_name TEXT,
    reminder_time TEXT
)
''')
cursor.execute('''
CREATE TABLE IF NOT EXISTS appointments (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    doctor_name TEXT,

    appointment_date TEXT,

    appointment_time TEXT
)
''')
cursor.execute('''
CREATE TABLE IF NOT EXISTS users (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    username TEXT,

    password TEXT
)
''')
conn.commit()
conn.close()

# HOME PAGE
@app.route('/')
def home():
    return render_template('index.html')

# UPLOAD + OCR + DATABASE
@app.route('/upload', methods=['POST'])
def upload():

    if 'prescription' not in request.files:
        return """
        <h1>No File Uploaded</h1>

        <a href="/">Go Back</a>
        """

    file = request.files['prescription']

    if file.filename == '':
        return """
        <h1>No File Selected</h1>

        <a href="/">Go Back</a>
        """

    # SAVE IMAGE
    filepath = os.path.join(
        app.config['UPLOAD_FOLDER'],
        file.filename
    )

    file.save(filepath)

    # OCR
    img = Image.open(filepath)

    extracted_text = pytesseract.image_to_string(img)
    if extracted_text.strip() == "":

        return """
        <h1>No Text Detected</h1>

        <a href="/">Go Back</a>
        """

    # SAVE TO DATABASE
    conn = sqlite3.connect('database.db')

    cursor = conn.cursor()

    cursor.execute(
        'INSERT INTO prescriptions (extracted_text) VALUES (?)',
        (extracted_text,)
    )

    conn.commit()

    conn.close()

    # DISPLAY RESULT
    return render_template(
    'result.html',
    text=extracted_text
)
# VIEW ALL PRESCRIPTIONS
@app.route('/history')
def history():

    conn = sqlite3.connect('database.db')

    cursor = conn.cursor()

    cursor.execute(
        'SELECT * FROM prescriptions'
    )

    data = cursor.fetchall()

    conn.close()

    return render_template(
        'history.html',
        data=data
    )
# DASHBOARD PAGE
@app.route('/dashboard')
def dashboard():

    conn = sqlite3.connect('database.db')

    cursor = conn.cursor()

    cursor.execute(
        'SELECT COUNT(*) FROM prescriptions'
    )

    total = cursor.fetchone()[0]

    conn.close()

    return render_template(
        'dashboard.html',
        total=total
    )
# REMINDER PAGE
@app.route('/reminder')
def reminder():

    return render_template(
        'reminder.html'
    )

# ADD REMINDER
@app.route('/add_reminder', methods=['POST'])
def add_reminder():

    medicine = request.form['medicine']

    reminder_time = request.form['time']

    conn = sqlite3.connect('database.db')

    cursor = conn.cursor()

    cursor.execute(
        '''
        INSERT INTO reminders
        (medicine_name, reminder_time)

        VALUES (?, ?)
        ''',
        (medicine, reminder_time)
    )

    conn.commit()

    conn.close()

    return f"""
    <h1>Reminder Saved Successfully</h1>

    <h3>Medicine: {medicine}</h3>

    <h3>Time: {reminder_time}</h3>

    <a href="/dashboard">Go Back</a>
    """
# VIEW ALL REMINDERS
@app.route('/view_reminders')
def view_reminders():

    conn = sqlite3.connect('database.db')

    cursor = conn.cursor()

    cursor.execute(
        'SELECT * FROM reminders'
    )

    reminders = cursor.fetchall()

    conn.close()

    return render_template(
        'view_reminders.html',
        reminders=reminders
    )
# START REMINDER THREAD
reminder_thread = Thread(
    target=check_reminders
)

reminder_thread.daemon = True

reminder_thread.start()
# START APPOINTMENT THREAD
appointment_thread = Thread(
    target=check_appointments
)

appointment_thread.daemon = True

appointment_thread.start()
# APPOINTMENT PAGE
@app.route('/appointment')
def appointment():

    return render_template(
        'appointment.html'
    )

# SAVE APPOINTMENT
@app.route('/add_appointment',
           methods=['POST'])

def add_appointment():

    doctor = request.form['doctor']

    date = request.form['date']

    time_value = request.form['time']

    conn = sqlite3.connect(
        'database.db'
    )

    cursor = conn.cursor()

    cursor.execute(
        '''
        INSERT INTO appointments
        (
            doctor_name,
            appointment_date,
            appointment_time
        )

        VALUES (?, ?, ?)
        ''',

        (
            doctor,
            date,
            time_value
        )
    )

    conn.commit()

    conn.close()

    return f"""
    <h1>
    Appointment Saved Successfully
    </h1>

    <h3>
    Doctor: {doctor}
    </h3>

    <h3>
    Date: {date}
    </h3>

    <h3>
    Time: {time_value}
    </h3>

    <a href="/dashboard">
    Go Back
    </a>
    """
# VIEW ALL APPOINTMENTS
@app.route('/view_appointments')
def view_appointments():

    conn = sqlite3.connect(
        'database.db'
    )

    cursor = conn.cursor()

    cursor.execute(
        'SELECT * FROM appointments'
    )

    appointments = cursor.fetchall()

    conn.close()

    return render_template(
        'view_appointments.html',
        appointments=appointments
    )
# DELETE PRESCRIPTION
@app.route(
    '/delete_prescription/<int:id>'
)

def delete_prescription(id):

    conn = sqlite3.connect(
        'database.db'
    )

    cursor = conn.cursor()

    cursor.execute(
        'DELETE FROM prescriptions WHERE id=?',
        (id,)
    )

    conn.commit()

    conn.close()

    return f"""
    <h1>
    Prescription Deleted Successfully
    </h1>

    <a href="/history">

    Go Back

    </a>
    """
# DELETE REMINDER
@app.route(
    '/delete_reminder/<int:id>'
)

def delete_reminder(id):

    conn = sqlite3.connect(
        'database.db'
    )

    cursor = conn.cursor()

    cursor.execute(
        'DELETE FROM reminders WHERE id=?',
        (id,)
    )

    conn.commit()

    conn.close()

    return f"""
    <h1>
    Reminder Deleted Successfully
    </h1>

    <a href="/view_reminders">

    Go Back

    </a>
    """
# DELETE APPOINTMENT
@app.route(
    '/delete_appointment/<int:id>'
)

def delete_appointment(id):

    conn = sqlite3.connect(
        'database.db'
    )

    cursor = conn.cursor()

    cursor.execute(
        'DELETE FROM appointments WHERE id=?',
        (id,)
    )

    conn.commit()

    conn.close()

    return f"""
    <h1>
    Appointment Deleted Successfully
    </h1>

    <a href="/view_appointments">

    Go Back

    </a>
    """
# REGISTER PAGE
@app.route('/register')
def register():

    return render_template(
        'register.html'
    )

# SAVE USER
@app.route('/register_user',
           methods=['POST'])

def register_user():

    username = request.form['username']

    password = request.form['password']

    conn = sqlite3.connect(
        'database.db'
    )

    cursor = conn.cursor()

    cursor.execute(
        '''
        INSERT INTO users
        (username, password)

        VALUES (?, ?)
        ''',

        (
            username,
            password
        )
    )

    conn.commit()

    conn.close()

    return """
    <h1>
    Registration Successful
    </h1>

    <a href="/login">

    Login Now

    </a>
    """

# LOGIN PAGE
@app.route('/login')
def login():

    return render_template(
        'login.html'
    )

# LOGIN USER
@app.route('/login_user',
           methods=['POST'])

def login_user():

    username = request.form['username']

    password = request.form['password']

    conn = sqlite3.connect(
        'database.db'
    )

    cursor = conn.cursor()

    cursor.execute(
        '''
        SELECT * FROM users

        WHERE username=?
        AND password=?
        ''',

        (
            username,
            password
        )
    )

    user = cursor.fetchone()

    conn.close()

    if user:

        return redirect('/dashboard')

    else:

        return """
        <h1>
        Invalid Username or Password
        </h1>

        <a href="/login">

        Try Again

        </a>
        """
# RUN SERVER
if __name__ == '__main__':
    app.run(debug=True)