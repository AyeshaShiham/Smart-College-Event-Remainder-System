from flask import Flask, request, redirect,url_for, flash, get_flashed_messages
import sqlite3

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler

from flask_login import LoginManager, login_user, logout_user, login_required, UserMixin,current_user
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
import os

load_dotenv()
def get_db():
    conn = sqlite3.connect('events.db', timeout=10, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn
# ---------------- EMAIL FUNCTION ----------------


server = smtplib.SMTP('smtp.gmail.com', 587, timeout=10)
def send_email(to_email, subject, message):

    sender_email = os.getenv("EMAIL_USER")
    sender_password = os.getenv("EMAIL_PASS")


    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = to_email
    msg['Subject'] = subject

    msg.attach(MIMEText(message, 'html'))

    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, to_email, msg.as_string()) 
        server.quit()

    except Exception as e:
        print("Email sending failed:", e)

def check_event_reminders():
    
    conn = get_db()
    events = conn.execute("SELECT * FROM events WHERE status='active'").fetchall()
    users = conn.execute("SELECT Email FROM users").fetchall()

    today = datetime.now().date()

    for event in events:

        if event['reminder_sent'] == 1:
            continue

        event_date = datetime.strptime(event['date'], "%Y-%m-%d").date()
        reminder_days = event['reminder_days']

        reminder_date = event_date - timedelta(days=reminder_days)

        if today == reminder_date:

            formatted_date = datetime.strptime(
                event['date'], "%Y-%m-%d"
            ).strftime("%d %B %Y")

            for user in users:

                subject = f"⏰ Reminder: {event['title']}"

                message = f"""
<html>
<body style="font-family: Arial; background:#f4f4f4; padding:20px;">
<div style="max-width:600px;margin:auto;background:white;padding:25px;border-radius:8px">

<h2 style="text-align:center;">⏰ Event Reminder</h2>

<p>Dear Students and Faculty,</p>

<table style="width:100%">
<tr>
<td><b>Event Title:</b></td>
<td>{event['title']}</td>
</tr>

<tr>
<td><b>Date:</b></td>
<td>{formatted_date}</td>
</tr>

<tr>
<td><b>Time:</b></td>
<td>{event['time']}</td>
</tr>

<tr>
<td><b>Venue:</b></td>
<td>{event['venue']}</td>
</tr>

</table>

<p style="margin-top:15px;">
{event['description']}
</p>

</div>
</body>
</html>
"""

                send_email(user[0], subject, message)

            # Mark reminder as sent
            conn.execute(
                "UPDATE events SET reminder_sent = 1 WHERE id = ?",
                (event['id'],)
            )
    conn.commit()
    conn.close()

scheduler = BackgroundScheduler()
scheduler.add_job(check_event_reminders, 'interval', hours=12, id="reminder_job", replace_existing=True)
scheduler.start()

app = Flask(__name__)
app.secret_key = 'college_events_2026'

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# ---------------- USER CLASS ----------------
class User(UserMixin):
    def __init__(self, user_id, fullname, email, role='student'):
        self.id = user_id
        self.fullname = fullname
        self.email = email
        self.role = role

@login_manager.user_loader
def load_user(user_id):
    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE UserID = ?', (user_id,)).fetchone()
    conn.close()

    if user:
        return User(user['UserID'], user['FullName'], user['Email'], user['Role'])
    return None


# ---------------- DATABASE ----------------
def init_db():
        conn = get_db()
        c = conn.cursor()

    # Users table
        c.execute('''
    CREATE TABLE IF NOT EXISTS users (
    UserID INTEGER PRIMARY KEY AUTOINCREMENT,
    FullName TEXT NOT NULL,
    Email TEXT UNIQUE NOT NULL,
    PasswordHash TEXT NOT NULL,
    Phone TEXT,
    Department TEXT,
    Role TEXT
)
    ''')

    # Events table
        c.execute('''
        CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT  ,
        description TEXT,
        date TEXT,
        time TEXT,
        venue TEXT,
        reminder_days INTEGER DEFAULT 1,
        reminder_sent INTEGER DEFAULT 0,
        status TEXT DEFAULT 'active'
    )
    ''')
        conn.commit()
        conn.close()
# ---------------- REGISTER ----------------

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        try:
            
                conn = get_db()
                c = conn.cursor()
                conn.execute('''
                INSERT INTO users 
                (FullName, Email, PasswordHash, Phone, Department, Role)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                request.form['fullname'],
                request.form['email'],
                generate_password_hash(request.form['password']),
                request.form['phone'],
                request.form['department'],
                request.form['role']
            ))
                conn.commit()
                conn.close()
            
                flash("Registration successful! Please login.", "success")
                return redirect('/login')

        except sqlite3.IntegrityError:
            error = "<div class='alert alert-danger'>Email already registered!</div>"
    else:
        error = ""

    body = f'''

<style>
.error-msg{{
color:#e74c3c;
font-size:14px;
}}

.valid-field{{
border-color:#2ecc71 !important;
}}


.form-control:focus{{
border-color:#28a745;
box-shadow:0 0 0 2px rgba(40,167,69,0.15);
}}

.register-btn{{
background:linear-gradient(135deg,#4f46e5,#7c3aed);
border:none;
color:white !important;
font-weight:600;
border-radius:8px;
padding:11px;
cursor:not-allowed;
transition:0.3s;
opacity:0.6;
}}

.register-btn:disabled{{
background:linear-gradient(135deg,#4f46e5,#7c3aed);
opacity:0.6;
}}
.register-btn.active{{
opacity:1;
cursor:pointer;
}}

.register-btn.active:hover{{
transform:translateY(-2px);
box-shadow:0 6px 18px rgba(124,58,237,0.35);
}}
</style>

<div class="container mt-5">
<div class="card shadow-lg p-4 register-card">

<h2 class="text-center mb-4 fw-bold">Create Account</h2>

{error}

<form method="POST" id="registerForm">

<div class="row">

<div class="col-md-6 mb-3">
<label class="form-label">Full Name</label>
<input type="text" id="fullname" name="fullname" class="form-control" required>
<small id="nameError" class="error-msg"></small>
</div>


<div class="col-md-6 mb-3">
<label class="form-label">Email</label>
<input type="email" id="email" name="email" class="form-control" required>
<small id="emailError" class="error-msg"></small>
</div>


<div class="col-md-6 mb-3">
<label class="form-label">Phone Number</label>
<input type="text" id="phone" name="phone" class="form-control" required>
<small id="phoneError" class="error-msg"></small>
</div>


<div class="col-md-6 mb-3">
<label class="form-label">Department</label>
<input type="text" id="department" name="department" class="form-control" required>
<small id="departmentError" class="error-msg"></small>
</div>


<div class="col-md-6 mb-3">
<label class="form-label">Role</label>
<select name="role" class="form-select" required>
<option value="">Select Role</option>
<option value="Student">Student</option>
<option value="Faculty">Faculty</option>
</select>
</div>


<div class="col-md-6 mb-3">
<label class="form-label">Password</label>
<input type="password" id="password" name="password" class="form-control" required>
<small id="passwordError" class="error-msg"></small>

</div>

</div>


<div class="d-grid mt-3">
<button type="submit" id="registerBtn" class="register-btn btn-lg" disabled>
Register
</button>
</div>

<div class="text-center mt-3">
Already have an account?
<a href="/login">Login here</a>
</div>

</form>

</div>
</div>


<script>

/* VARIABLES */

const nameInput = document.getElementById("fullname")
const nameError = document.getElementById("nameError")

const emailInput = document.getElementById("email")
const emailError = document.getElementById("emailError")

const phoneInput = document.getElementById("phone")
const phoneError = document.getElementById("phoneError")

const departmentInput = document.getElementById("department")
const departmentError = document.getElementById("departmentError")

const password = document.getElementById("password")
const passwordError = document.getElementById("passwordError")

const registerBtn = document.getElementById("registerBtn")

let validEmail = false


/* NAME VALIDATION */

nameInput.addEventListener("input", function(){{

const namePattern = /^[A-Za-z ]+$/

if(!nameInput.value.match(namePattern)){{
nameError.innerText="Only alphabets allowed"
}}
else{{
nameError.innerText=""
}}

checkForm()

}})



/* EMAIL VALIDATION */

/* EMAIL VALIDATION + DATABASE CHECK */

emailInput.addEventListener("input", async function(){{

const pattern = /^[^ ]+@[^ ]+[.][a-z]{{2,3}}$/

if(!emailInput.value.match(pattern)){{
emailError.innerText="Invalid email format"
emailError.style.color="red"
validEmail=false
checkForm()
return
}}

const response = await fetch(`/check_email?email=${{emailInput.value}}`)
const data = await response.json()

if(data.exists){{
emailError.innerText="Email already registered"
emailError.style.color="red"
validEmail=false
}}
else{{
emailError.innerText="Email available"
emailError.style.color="green"
validEmail=true
}}

checkForm()

}})

/* PHONE VALIDATION */

phoneInput.addEventListener("input", function(){{

const phonePattern = /^[0-9]{{10}}$/

if(!phoneInput.value.match(phonePattern)){{
phoneError.innerText="Phone Number must be 10 digits"
}}
else{{
phoneError.innerText=""
}}

checkForm()

}})

/* DEPARTMENT VALIDATION */

departmentInput.addEventListener("input", function(){{

const departmentPattern = /^[A-Za-z ]+$/

if(!departmentInput.value.match(departmentPattern)){{
departmentError.innerText="Only alphabets allowed"
}}
else{{
departmentError.innerText=""
}}

checkForm()

}})

/* PASSWORD VALIDATION*/

password.addEventListener("input", function(){{

if(password.value.length < 6){{
passwordError.innerText="Password must be at least 6 characters"
}}
else{{
passwordError.innerText=""
}}

checkForm()

}})


/* ENABLE REGISTER BUTTON */

function checkForm(){{

const name = nameInput.value
const phone = phoneInput.value
const pass = password.value

const namePattern = /^[A-Za-z ]+$/

if(name.match(namePattern) && phone.length==10 && pass.length>=6 && validEmail && departmentInput.value.length>0){{
registerBtn.disabled=false
registerBtn.classList.add("active")
}}
else{{
registerBtn.disabled=true
registerBtn.classList.remove("active")
}}

}}
</script>

    '''

    return render_page("Register", body)

@app.route('/check_email')
def check_email():

    email = request.args.get('email')

    conn = get_db()

    user = conn.execute(
        "SELECT * FROM users WHERE Email = ?",
        (email,)
    ).fetchone()

    conn.close()

    if user:
        return {"exists": True}
    else:
        return {"exists": False}

# ---------------- LOGIN ROUTE ----------------


@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':
        conn = get_db()
        user = conn.execute(
            'SELECT * FROM users WHERE Email = ?',
            (request.form['email'],)
        ).fetchone()

        conn.close()

        if user and check_password_hash(user['PasswordHash'], request.form['password']):
            login_user(User(user['UserID'], user['FullName'], user['Email'], user['Role']))
            flash("Login successful!", "success")
            return redirect(url_for('dashboard'))
        else:
            error = "<div class='alert alert-danger'>Invalid email or password</div>"
    else:
        error = ""
    body = f'''
<style>

/* PAGE */

body{{

    font-family: 'Poppins', sans-serif;
    background:linear-gradient(135deg,#eef2ff,#f8fafc);
    height:100vh;
    margin:0;
    display:flex;
    justify-content:center;
    align-items:center;
    padding-top:0px;   /* space for fixed navbar */
}}


/* FIXED NAVBAR */

.navbar{{
position:fixed;
top:0;
width:100%;
background:linear-gradient(135deg,#4f46e5,#7c3aed);
}}


/* LOGIN CARD */

.card{{
width:380px;
border:1px solid #e0e0e0;
border-radius:14px;
padding:35px;
background:#ffffff;
border-radius:15px;
box-shadow:0 15px 40px rgba(0,0,0,0.08);
border:1px solid #f1f1f1;
transition:0.3s;
}}

.card:hover{{
transform:translateY(-3px);
box-shadow:0 12px 35px rgba(0,0,0,0.12);
}}


/* TITLE */

.card h2{{
font-size:28px;
font-weight:700;
letter-spacing:1px;
color:#1c1e21;
margin-bottom:8px;
text-align:center;
}}

.subtitle{{
text-align:center;
color:#4b5563;
margin-bottom:25px;
}}


/* INPUT FIELDS */

.form-control{{
border-radius:8px;
padding:10px;
border:1px solid #ccc;
transition:0.25s;
}}

.form-control:focus{{
border-color:#7c3aed;
box-shadow:0 0 0 3px rgba(124,58,237,0.15);
}}

.input-group-text{{
background:#f1f5f9;
border:1px solid #ccc;
color:#6b7280;
}}

.input-group .form-control{{
border-left:0;
}}
/* LOGIN BUTTON */

#loginBtn{{
background:linear-gradient(135deg,#4f46e5,#7c3aed);
border:none;
color:white;
font-weight:600;
border-radius:8px;
padding:11px;
cursor:not-allowed;
transition:0.3s;
opacity:0.6;
}}

#loginBtn.active{{
opacity:1;
cursor:pointer;
}}

#loginBtn.active:hover{{
transform:translateY(-2px);
box-shadow:0 6px 18px rgba(124,58,237,0.35);
}}


/* LINK */

a{{
text-decoration:none;
font-weight:600;
color:#7c3aed;
}}

a:hover{{
text-decoration:underline;
}}

a:hover{{
text-decoration:underline;
}}

</style>
<div class="d-flex justify-content-center align-items-center" style="height:calc(100vh - 70px);">
<div class="col-md-4">
<div class="card shadow p-4">

<h2 class="text-center mb-4">Login</h2>
<p class="subtitle">
Sign in to manage and stay updated with college events
</p>

{error}

<form method="POST" id="loginForm">

<div class="mb-3">
<label class="form-label">Email</label>
<div class="input-group">
<span class="input-group-text">
<i class="bi bi-envelope-fill"></i>
</span>
<input type="email" id="email" name="email" class="form-control" placeholder="Enter your email" required>
</div>
<small id="emailError" style="color:red;"></small>
</div>

<div class="mb-3">
<label class="form-label">Password</label>
<div class="input-group">
<span class="input-group-text">
<i class="bi bi-lock-fill"></i>
</span>
<input type="password" id="password" name="password" class="form-control" placeholder="Enter your password" required>
</div>
</div>

<div class="d-grid">
<button type="submit" id="loginBtn" class="btn" disabled>Login</button>
</div>

</form>

<div class="text-center mt-3">
Don’t have an account?
<a href="/register">Create one</a>
</div>

</div>
</div>
</div>


<script>

const emailInput = document.getElementById("email");
const passwordInput = document.getElementById("password");
const loginBtn = document.getElementById("loginBtn");

const emailError = document.getElementById("emailError");

function checkInputs(){{

    const emailPattern = /^[^ ]+@[^ ]+[.][a-z]{{2,3}}$/;

    if(!emailInput.value.match(emailPattern)){{
        emailError.innerText = "Invalid email format";
    }}
    else{{
        emailError.innerText = "";
    }}

    if(passwordInput.value.length >= 6 && emailInput.value.match(emailPattern)){{
        loginBtn.disabled = false;
        loginBtn.classList.add("active");
    }}
    else{{
        loginBtn.disabled = true;
        loginBtn.classList.remove("active");
    }}

}}

emailInput.addEventListener("input", checkInputs);
passwordInput.addEventListener("input", checkInputs);

</script>

'''
    return render_page("Login", body)    

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect('/login')

# ========================================
# SIMPLIFIED TEMPLATES - NO JINJA CONFLICTS
# ========================================
def render_page(title, body):
    messages = get_flashed_messages(with_categories=True)
    flash_html = ""
    for category, message in messages:
        flash_html += f"""
        <div class="alert alert-{category}" role="alert">
            {message}
        </div>
        """

    navbar_buttons = ""
    if current_user.is_authenticated:
        if request.path == "/dashboard":
            switch_button = """
            <a class="nav-link px-3" href="/">
            <i class="bi bi-house-door"></i> Home
            </a>
            """

        elif request.path == "/":
            switch_button = """
            <a class="nav-link px-3" href="/dashboard">
           <i class="bi bi-grid-1x2-fill"></i>Dashboard
            </a>
            """

        else:
            switch_button = ""

        navbar_buttons = f"""
        <div class="collapse navbar-collapse">
        <div class="navbar-nav ms-auto align-items-center">
        {switch_button}
        """
        navbar_buttons += f"""
        <span class="text-white me-2 fw-semibold">
        👤 {current_user.fullname}
        </span>

        <span class="text-warning me-3">
        <i class="bi bi-person-badge"></i> {current_user.role}
        </span>

        <a class="btn btn-outline-light btn-sm px-3" href="/logout">
        <i class="bi bi-box-arrow-right"></i> Logout
        </a>

        </div>
        </div>
        """

    return f'''

<!DOCTYPE html>
<html>
<head>
    <title>{title}</title>
    <link href="https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.0/font/bootstrap-icons.css" rel="stylesheet">

    <style>
body{{
font-family:'Poppins',sans-serif;
background:linear-gradient(135deg,#eef2ff,#f8fafc);
margin:0;
padding:0;
}}

.card{{
border-radius:14px;
}}

.btn{{
border-radius:8px;
}}
.hero
{{ background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%);
    color: white; border-radius: 20px;
}}
.event-card {{ transition: all 0.3s; }}
.event-card:hover {{ transform: translateY(-10px); box-shadow: 0 20px 40px rgba(0,0,0,0.1); }}
.alert{{
position:fixed;
top:80px;
left:50%;
transform:translateX(-50%);
z-index:1000;
min-width:400px;
}}

.navbar .btn:hover{{
    background-color: #0dcaf0 ;
    color: black !important;
}}

.navbar .nav-link{{
color:white;
font-weight:500;
padding:6px 12px;
border-radius:6px;
transition:0.25s;
}}

.navbar .nav-link:hover{{
background:rgba(255,255,255,0.25);
color:#fff;
box-shadow:0 4px 10px rgba(0,0,0,0.15);
}}
    </style>
</head>
<body>
  	<nav class="navbar navbar-expand-lg navbar-dark bg-dark shadow-sm" style="background: linear-gradient(135deg,#4f46e5,#7c3aed);">
                <div class="container">
                <a class="navbar-brand fw-bold fs-3" href="/">🎓 Smart College Event System</a>
                {navbar_buttons}
                 </div>
              </nav>
    {flash_html}
    <div class="container mt-5">
                {body}
    </div>
    <script>
    setTimeout(function(){{
        let alerts = document.querySelectorAll('.alert');
        alerts.forEach(function(alert){{
            alert.style.display = 'none';
            alert.style.transition = "opacity 0.5s";
            alert.style.opacity = "0";
            setTimeout(function(){{
                alert.style.display = "none";
        }},500);
        }});
    }},3000);
    </script>

</body>
</html>
'''

@app.route('/dashboard', methods=['GET', 'POST'])
@login_required
def dashboard():
    if request.method == 'POST':
        conn = get_db()
        c = conn.cursor()
        c.execute('''INSERT INTO events (title, description, date, time, venue, reminder_days)
                    VALUES (?, ?, ?, ?, ?, ?)''',
                 (request.form['title'], request.form['description'],
                  request.form['date'], request.form['time'],
                  request.form['venue'], int(request.form['reminder_days'])))
        conn.commit()
        conn.close()
        return redirect('/events')
    
    # Get stats and events
    conn = get_db()
    c = conn.cursor()
    total = c.execute("SELECT COUNT(*) FROM events WHERE status='active'").fetchone()[0]
    today = datetime.now().strftime('%Y-%m-%d')
    upcoming = c.execute("SELECT COUNT(*) FROM events WHERE date >= ? AND status='active'", (today,)).fetchone()[0]
    
    events = c.execute('''SELECT * FROM events WHERE status='active' 
                         AND date >= ? ORDER BY date, time LIMIT 6''', (today,)).fetchall()
    conn.close()
    
    # Build events HTML
    events_html = ''
    for event in events:
        event_date = datetime.strptime(event[3], '%Y-%m-%d')
        days_left = (event_date.date() - datetime.now().date()).days
        badge_class = 'success' if days_left > 0 else 'danger'
        badge_text = f"In {days_left} days" if days_left > 0 else "TODAY!"
        
        events_html += f'''
        <div class="col-lg-4 col-md-6 mb-4">
            <div class="card event-card shadow-lg h-100">
                <div class="card-header bg-gradient text-black" style="background: linear-gradient(45deg, #10b981, #059669);">
                    <h5 class="mb-0 fw-bold">{event[1]}</h5>
                </div>
                <div class="card-body">
                    <p class="card-text text-muted">{event[2]}</p>
                    <div class="d-flex justify-content-between mb-2">
                        <span class="fw-bold text-primary">📅 {event[3]}</span>
                        <span class="fw-bold text-info">🕒 {event[4]}</span>
                    </div>
                    <p class="fw-semibold text-success mb-2">📍 {event[5]}</p>
                    <span class="badge bg-{badge_class} fs-6 px-3 py-2">{badge_text}</span>
<br>
<span class="badge bg-warning text-dark fs-6 mt-2">
⏳ {days_left} Days Left
</span>
                </div>
            </div>
        </div>'''
    
    body = f'''
        <style>
            .event-card{{
                transition: all 0.3s ease;
                border-radius:12px;
                    }}

            .event-card:hover{{
                transform: translateY(-6px);
                box-shadow:0 10px 25px rgba(0,0,0,0.15);
            }}
            </style>
    <div class="hero text-center py-5 mb-5">
        <h1 class="display-3 fw-bold mb-3">College Event Dashboard</h1>
        <p class="lead fs-4">Never miss your college events again! 🎓</p>
       <div class="mt-4">
       <a href="/events" class="btn btn-outline-light btn-lg me-3">View All Events</a>
       {("<a href='/add_event' class='btn btn-light btn-lg me-3'>Add Event</a>" if current_user.role == "Faculty" else "")}
        </div>
    </div>
    
    <div class="row g-4 mb-5">
        <div class="col-md-4">
            <div class="card border-0 shadow h-100 text-center p-4 bg-light event-card">
                <div class="display-4 text-primary mb-2 " >📊 {total}</div>
                <h4>Total Events</h4>
            </div>
        </div>
        <div class="col-md-4">
            <div class="card border-0 shadow h-100 text-center p-4 bg-light event-card">
                <div class="display-4 text-success mb-2 ">📅 {upcoming}</div>
                <h4>Upcoming</h4>
            </div>
        </div>
        <div class="col-md-4">
            <div class="card border-0 shadow h-100 text-center p-4 bg-light event-card">
                <div class="display-4 text-warning mb-2 ">🔔 0</div>
                <h4>Today Reminders</h4>
            </div>
        </div>
    </div>
    
    <h2 class="mb-4 fw-bold">Upcoming Events</h2>
    <div class="row">
        {events_html or '<div class="col-12"><div class="alert alert-info text-center"><h4>No upcoming events</h4><p class="mb-0">Be the first to add one!</p></div></div>'}
    </div>
    
    <div class="text-center mt-2">
    {("<a href='/add_event' class='btn btn-primary btn-lg px-5 py-3 fs-4'>➕ Schedule New Event</a>" if current_user.role == "Faculty" else "")}    
    </div>
    '''
    
    return render_page("College Event Dashboard", body)

@app.route('/events')
@login_required
def events():
    conn = get_db()
    events = conn.execute('SELECT * FROM events WHERE status="active" ORDER BY date, time').fetchall()
    conn.close()
    
    events_html = ''
    today_str = datetime.now().strftime('%Y-%m-%d')
    
    for event in events:
        actions_html = ""
        if current_user.role == "Faculty":
            actions_html = f"""
           <div class="btn-group btn-group-sm" role="group">
            <a href="/edit/{event[0]}" class="btn btn-outline-light" title="Edit">
             <i class="bi bi-pencil"></i> ✏️
            </a>
            <a href="/delete/{event[0]}" class="btn btn-outline-danger"
           onclick="return confirm('Are you sure? Delete \\'{event[1]}\\'?')" title="Delete">
             <i class="bi bi-trash"></i> 🗑️
            </a>
        </div>
        """
        event_date = datetime.strptime(event[3], '%Y-%m-%d')
        days_left = (event_date.date() - datetime.now().date()).days
        badge_class = 'success' if days_left > 0 else 'danger'
        badge_text = f"In {days_left} days" if days_left > 0 else "TODAY!"
        
        events_html += f'''

        <div class="col-lg-4 col-md-6 mb-4">
            <div class="card event-card shadow-lg h-100">
            
                <div class="card-header position-relative p-3">
                <div class="d-flex justify-content-between align-items-start mb-2">

                <h5 class="mb-0 fw-bold text-black">{event[1]}</h5>

                {actions_html}

                </div>
            </div>
            
                <div class="card-body d-flex flex-column p-4">
                    <p class="flex-grow-1 mb-4 text-muted">{event[2]}</p>
                    
                    <div class="row g-3 mb-4">
                        <div class="col-4 text-center">
                            <div class="fw-bold fs-5 text-primary mb-1">{event[3]}</div>
                            <small class="text-muted">📅 Date</small>
                        </div>
                        <div class="col-4 text-center">
                            <div class="fw-bold fs-5 text-info mb-1">{event[4]}</div>
                            <small class="text-muted">🕒 Time</small>
                        </div>
                        <div class="col-4 text-center">
                            <div class="fw-bold fs-5 text-success mb-1">{event[5]}</div>
                            <small class="text-muted">📍 Venue</small>
                        </div>
                    </div>
                    
                    <div class="mt-auto d-flex justify-content-between align-items-end">
                        <span class="badge bg-{badge_class} fs-6 px-4 py-2 fw-semibold">
                            {badge_text}
                        </span>
                        <span class="text-muted small">
                            Reminder: {event[6]} days before
                        </span>
                    </div>
                </div>
            </div>
        </div>'''
    
    body = f'''
    <div class="d-flex justify-content-between align-items-center mb-5">
        <div>
            <h1 class="display-5 fw-bold mb-0">📋 All Events ({len(events)})</h1>
            <p class="mb-0 text-muted">Manage your college events</p>
        </div>
        {"<a href='/add_event' class='btn btn-success btn-lg px-5'>➕ Add New Event</a>" if current_user.role == "Faculty" else ""}
    </div>
    
    {("<div class='alert alert-info text-center py-5'><h4>🎉 No events yet!</h4><p>Add your first event above.</p></div>" if not events else f'<div class="row g-4">{events_html}</div>')}
    
    <div class="text-center mt-3">
        <a href="/" class="btn btn-outline-primary btn-lg px-5 me-3">🏠 Dashboard</a>
        {("<a href='/add_event' class='btn btn-success btn-lg px-5'>➕ Add Event</a>" if current_user.role == "Faculty" else "")}
    </div>
    '''
    return render_page("All College Events", body)


@app.route('/')
def home():

    body = '''


<style>
.hero-section{
    background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%);
    color:white;
    padding:90px 30px;
    border-radius:12px;
    text-align:center;
    min-height:350px;
}


.hero-section h1{
    font-weight:700;
    font-size:48px;
}

.hero-section p{
    font-size:18px;
    margin-top:15px;
}

.stat-card{
    border:none;
    border-radius:12px;
    padding:25px;
    text-align:center;
    box-shadow:0 4px 15px rgba(0,0,0,0.1);
    transition:0.3s;
}

.stat-card:hover{
    transform:translateY(-6px);
    box-shadow:0 6px 20px rgba(0,0,0,0.15);
}

.stat-icon{
    font-size:40px;
    color:#0d6efd;
}

.section-title{
    text-align:center;
    margin:50px 0 30px;
    font-weight:600;
}

</style>


<div class="hero-section">

<h1>🎓 Smart College Event System</h1>

<p>
Stay informed about all college events in one place.
Never miss important seminars, workshops, or cultural programs.
</p>

<a href="/login" class="btn btn-light btn-lg mt-3 me-2">
<i class="bi bi-box-arrow-in-right"></i> Login
</a>

<a href="/register" class="btn btn-outline-light btn-lg mt-3">
<i class="bi bi-person-plus"></i> Register
</a>


</div>


<h3 class="section-title">📊 Platform Highlights</h3>

<div class="row g-4">

<div class="col-md-4">
<div class="stat-card">
<div class="stat-icon">
<i class="bi bi-calendar-event"></i>
</div>
<h4>All Events</h4>
<p>
View upcoming college events in a simple and organized format.
</p>
</div>
</div>

<div class="col-md-4">
<div class="stat-card">
<div class="stat-icon">
<i class="bi bi-bell"></i>
</div>
<h4>Event Reminders</h4>
<p>
Stay updated with notifications about upcoming activities.
</p>
</div>
</div>

<div class="col-md-4">
<div class="stat-card">
<div class="stat-icon">
<i class="bi bi-envelope"></i>
</div>
<h4>Email Alerts</h4>
<p>
Users receive notifications when new events are created.
</p>
</div>
</div>

</div>


<h3 class="section-title">⭐ Why Use This Platform?</h3>

<div class="row g-4">

<div class="col-md-6">
<ul class="list-group list-group-flush">
<li class="list-group-item">
<i class="bi bi-check-circle text-success"></i>
Easy event access
</li>

<li class="list-group-item">
<i class="bi bi-check-circle text-success"></i>
Centralized event platform
</li>

<li class="list-group-item">
<i class="bi bi-check-circle text-success"></i>
Clean and user friendly interface
</li>
</ul>
</div>

<div class="col-md-6">
<ul class="list-group list-group-flush">

<li class="list-group-item">
<i class="bi bi-check-circle text-success"></i>
Faculty managed events
</li>

<li class="list-group-item">
<i class="bi bi-check-circle text-success"></i>
Secure login system
</li>

<li class="list-group-item">
<i class="bi bi-check-circle text-success"></i>
Accessible anytime online
</li>

</ul>
</div>

</div>

'''

    return render_page("Home", body)



@app.route('/add_event', methods=['GET', 'POST'])
@login_required
def add_event():

    # 🔒 Allow only Faculty
    if current_user.role != "Faculty":
        body = '''
        <div class="d-flex justify-content-center align-items-center" style="height:70vh;">
            <div class="card shadow-lg border-0 text-center p-5" style="max-width:500px;">
                <div class="display-1 text-danger mb-3">🚫</div>
                <h2 class="fw-bold text-danger">Access Denied</h2>
                <p class="text-muted mt-3">
                    Only <strong>Faculty Members</strong> are allowed to create events.
                </p>
                <a href="/" class="btn btn-primary mt-4 px-4">⬅ Back to Dashboard</a>
            </div>
        </div>
        '''
        return render_page("Access Denied", body)
    if request.method == 'POST':
        conn = get_db()
        c = conn.cursor()
        c.execute('''INSERT INTO events (title, description, date, time, venue, reminder_days)
                    VALUES (?, ?, ?, ?, ?, ?)''',
                 (request.form['title'], request.form['description'],
                  request.form['date'], request.form['time'],
                  request.form['venue'], int(request.form['reminder_days'])))
        conn.commit()

        # Get all user emails
        users = conn.execute("SELECT Email FROM users").fetchall()

        for user in users:
            subject = f"📅 New Event: {request.form['title']}"
            formatted_date = datetime.strptime(request.form['date'], "%Y-%m-%d").strftime("%d %B %Y")
            message = f"""
<html>
<body style="font-family: Arial, sans-serif; background-color:#f4f4f4; padding:20px;">

<div style="max-width:600px; margin:auto; background:white; padding:25px; border-radius:8px; box-shadow:0 2px 6px rgba(0,0,0,0.1);">

    <div style="text-align:center; margin-bottom:20px;">
        <h2 style="color:#2c3e50; text-align:center;">
        📢 New Event Announcement
    </h2>

    <p>Dear Students and Faculty,</p>

    <p>A new event has been scheduled in our college. Please find the details below.</p>

    <table style="width:100%; border-collapse:collapse; margin-top:15px;">
        <tr>
            <td style="padding:8px;"><strong>Event Title:</strong></td>
            <td>{request.form['title']}</td>
        </tr>

        <tr>
            <td style="padding:8px;"><strong>Date:</strong></td>
            <td>{formatted_date}</td>
        </tr>

        <tr>
            <td style="padding:8px;"><strong>Time:</strong></td>
            <td>{request.form['time']}</td>
        </tr>

        <tr>
            <td style="padding:8px;"><strong>Venue:</strong></td>
            <td>{request.form['venue']}</td>
        </tr>
        
        </table>
 
        <p style="margin-top:15px; line-height:1.6;">
{request.form['description']}
</p>
    

    <hr style="margin-top:25px; border:none; border-top:1px solid #e0e0e0;">

    <div style="text-align:center; font-size:13px; color:#666; line-height:1.5; margin-top:10px;">
    <strong>Bon Secours College for Women</strong><br>
    Thanjavur<br>
    <span style="font-size:12px; color:#888;">
        This is an automated event notification email.    </span>
</div>
    

</div>

</body>
</html>
"""
            send_email(user[0], subject, message)

        conn.close()
        flash("Event created successfully!", "success")
        return redirect('/events')
    
    body = '''
    <div class="row justify-content-center">
        <div class="col-lg-8">
            <div class="card shadow-lg border-0">
                <div class="card-header bg-success text-black text-center py-4">
                    <h2 class="mb-0 fw-bold">➕ Add New College Event</h2>
                    <p class="mb-0 opacity-75">Schedule events with automatic reminders</p>
                </div>
                <div class="card-body p-5">
                    <form method="POST">
                        <div class="row g-4">
                            <div class="col-md-6">
                                <label class="form-label fw-bold fs-5 mb-2">Event Title *</label>
                                <input name="title" class="form-control form-control-lg" placeholder="e.g. Freshers Party 2026" required>
                            </div>
                            <div class="col-md-6">
                                <label class="form-label fw-bold fs-5 mb-2">Reminder Setting</label>
                                <select name="reminder_days" class="form-select form-select-lg">
                                    <option value="1">🔔 1 day before</option>
                                    <option value="3" selected>🔔 3 days before</option>
                                    <option value="7">🔔 1 week before</option>
                                </select>
                            </div>
                        </div>
                        
                        <div class="mb-4 mt-4">
                            <label class="form-label fw-bold fs-5 mb-2">Event Description *</label>
                            <textarea name="description" class="form-control" rows="4" 
                                      placeholder="Brief description of the event..." required></textarea>
                        </div>
                        
                        <div class="row g-4">
                            <div class="col-md-4">
                                <label class="form-label fw-bold fs-5 mb-2">📅 Date *</label>
                                <input type="date" name="date" class="form-control form-control-lg" required>
                            </div>
                            <div class="col-md-4">
                                <label class="form-label fw-bold fs-5 mb-2">🕒 Time *</label>
                                <input type="time" name="time" class="form-control form-control-lg" required>
                            </div>
                            <div class="col-md-4">
                                <label class="form-label fw-bold fs-5 mb-2">📍 Venue *</label>
                                <input name="venue" class="form-control form-control-lg" 
                                       placeholder="e.g. Main Auditorium" required>
                            </div>
                        </div>
                        
                        <div class="d-grid gap-3 d-md-flex justify-content-md-between mt-5">
                            <button type="submit" class="btn btn-success btn-lg px-5 py-3 fs-5 flex-fill me-md-2">
                                💾 Create Event
                            </button>
                            <a href="/" class="btn btn-outline-secondary btn-lg px-5 py-3 fs-5 flex-fill">← Back</a>
                        </div>
                    </form>
                </div>
            </div>
        </div>
    </div>
    '''
    return render_page("Add College Event", body)

@app.route('/edit/<int:event_id>', methods=['GET', 'POST'])
@login_required
def edit_event(event_id):

    if current_user.role != "Faculty":
        return redirect("/events")

    conn = get_db()
    c = conn.cursor()

    event = c.execute(
        "SELECT * FROM events WHERE id=? AND status='active'", 
        (event_id,)
    ).fetchone()

    if not event:
        conn.close()
        return redirect('/events')

    if request.method == 'POST':

        c.execute('''
      UPDATE events SET
title=?, description=?, date=?, time=?, venue=?, reminder_days=?, reminder_sent=0
WHERE id=?
        ''', (
            request.form['title'],
            request.form['description'],
            request.form['date'],
            request.form['time'],
            request.form['venue'],
            int(request.form['reminder_days']),
            event_id
        ))

        conn.commit()

        users = conn.execute("SELECT Email FROM users").fetchall()

        for user in users:
            send_email(user[0], "Event Updated", f"Event '{request.form['title']}' has been updated.")

        conn.close()

        flash("Event updated successfully!", "success")
        return redirect('/events')

    conn.close()
    body = f'''
    <div class="row justify-content-center">
        <div class="col-lg-8">
            <div class="card shadow-lg border-0">
                <div class="card-header bg-warning text-dark text-center py-4">
                    <h2 class="mb-0 fw-bold">✏️ Edit Event</h2>
                    <p class="mb-0 opacity-75">Update: {event[1]}</p>
                </div>
                <div class="card-body p-5">
                    <form method="POST">
                        <div class="row g-4">
                            <div class="col-md-6">
                                <label class="form-label fw-bold fs-5 mb-2">Event Title *</label>
                                <input name="title" class="form-control form-control-lg" 
                                       value="{event[1]}" required>
                            </div>
                            <div class="col-md-6">
                                <label class="form-label fw-bold fs-5 mb-2">Reminder Setting</label>
                                <select name="reminder_days" class="form-select form-select-lg">
                                    <option value="1" {'selected' if event[6]==1 else ''}>🔔 1 day before</option>
                                    <option value="3" {'selected' if event[6]==3 else ''}>🔔 3 days before</option>
                                    <option value="7" {'selected' if event[6]==7 else ''}>🔔 1 week before</option>
                                </select>
                            </div>
                        </div>
                        
                        <div class="mb-4 mt-4">
                            <label class="form-label fw-bold fs-5 mb-2">Event Description *</label>
                            <textarea name="description" class="form-control" rows="4" required>{event[2]}</textarea>
                        </div>
                        
                        <div class="row g-4">
                            <div class="col-md-4">
                                <label class="form-label fw-bold fs-5 mb-2">📅 Date *</label>
                                <input type="date" name="date" class="form-control form-control-lg" 
                                       value="{event[3]}" required>
                            </div>
                            <div class="col-md-4">
                                <label class="form-label fw-bold fs-5 mb-2">🕒 Time *</label>
                                <input type="time" name="time" class="form-control form-control-lg" 
                                       value="{event[4]}" required>
                            </div>
                            <div class="col-md-4">
                                <label class="form-label fw-bold fs-5 mb-2">📍 Venue *</label>
                                <input name="venue" class="form-control form-control-lg" 
                                       value="{event[5]}" required>
                            </div>
                        </div>
                        
                        <div class="d-grid gap-3 d-md-flex justify-content-md-between mt-5">
                            <button type="submit" class="btn btn-warning btn-lg px-5 py-3 fs-5 flex-fill me-md-2">
                                💾 Update Event
                            </button>
                            <a href="/" class="btn btn-outline-secondary btn-lg px-5 py-3 fs-5 flex-fill">← Cancel</a>
                        </div>
                    </form>
                </div>
            </div>
        </div>
    </div>
    '''
    return render_page("Edit College Event", body)

@app.route('/delete/<int:id>')
@login_required
def delete_event(id):

    if current_user.role != "Faculty":
        return redirect("/events")

    conn = get_db()
    c = conn.cursor()

    # DELETE EVENT
    c.execute("UPDATE events SET status='deleted' WHERE id=?", (id,))
    conn.commit()
    conn.close()

    flash("Event deleted successfully", "success")
    return redirect("/events")




if __name__ == '__main__':
    init_db()
    print("\n🚀 COLLEGE EVENT REMINDER SYSTEM")
    print("🌐 http://127.0.0.1:5000")
    print("✅ Form FIXED - Works perfectly now!")
    app.run(debug=True, host='127.0.0.1', port=5000)
