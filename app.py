from flask import Flask, render_template, request, redirect, session, send_file
import pickle
import io
from reportlab.pdfgen import canvas
import json
import os
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'secret-key'

# === File-based user storage ===
USER_FILE = 'users.json'

def load_users():
    if os.path.exists(USER_FILE):
        with open(USER_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_users(users):
    with open(USER_FILE, 'w') as f:
        json.dump(users, f)

# Load trained model
model = pickle.load(open('model.pkl', 'rb'))

input_fields = [
    'aluminium', 'ammonia', 'arsenic', 'barium', 'cadmium', 'chloramine',
    'chromium', 'copper', 'flouride', 'bacteria', 'viruses', 'lead',
    'nitrates', 'nitrites', 'mercury', 'perchlorate', 'radium',
    'selenium', 'silver', 'uranium'
]

@app.route('/')
def home():
    return redirect('/login')

@app.route('/login', methods=['GET', 'POST'])
def login():
    users = load_users()
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if username in users and users[username] == password:
            session['user'] = username
            return redirect('/predict_form')
        else:
            return render_template('login.html', error="Invalid credentials")
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    users = load_users()
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        if username in users:
            return render_template('register.html', error="Username already exists")

        users[username] = password
        save_users(users)
        return redirect('/login')

    return render_template('register.html')

@app.route('/predict_form')
def predict_form():
    if 'user' not in session:
        return redirect('/login')
    return render_template('predict_form.html', input_fields=input_fields)

@app.route('/predict', methods=['GET', 'POST'])
def predict():
    prediction = None
    form_data = {}
    if request.method == 'POST':
        try:
            form_data = request.form
            features = [float(form_data[field]) for field in input_fields]
            result = model.predict([features])[0]
            prediction = 'Safe' if result == 1 else 'Not Safe'

            session['form_data'] = form_data
            session['prediction'] = prediction

        except Exception as e:
            prediction = f"Error: {str(e)}"
    return render_template('dashboard.html', prediction=prediction, form_data=form_data)

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect('/login')

    prediction = session.get('prediction')
    form_data = session.get('form_data')

    if prediction and form_data:
        return render_template('dashboard.html', prediction=prediction, form_data=form_data)

    return redirect('/predict_form')

@app.route('/download-pdf', methods=['POST'])
def download_pdf():
    if 'form_data' not in session or 'prediction' not in session:
        return redirect('/dashboard')

    form_data = session['form_data']
    prediction = session['prediction']

    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    c.setTitle("AquaSense Water Quality Report")
    width, height = A4

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    analyst_name = session['user']
    location = "Bangalore, India"

    title = "\ud83d\udca7 AQUASENSE"
    c.setFont("Helvetica-Bold", 16)
    text_width = c.stringWidth(title, "Helvetica-Bold", 16)
    c.setFillColor(colors.HexColor("#007BFF"))
    c.drawString((width - text_width) / 2, 790, title)
    c.setFillColor(colors.black)

    c.setFont("Helvetica", 10)
    c.drawString(50, 765, f"Analyst: {analyst_name}")
    c.drawString(250, 765, f"Location: {location}")
    c.drawString(450, 765, f"Date: {now}")

    y = 750
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "Water Quality Parameters")
    y -= 20

    c.setFont("Helvetica-Bold", 10)
    c.drawString(50, y, "Parameter")
    c.drawString(200, y, "Your Value")
    c.drawString(320, y, "WHO Limit")
    c.drawString(430, y, "Status")
    y -= 10
    c.line(50, y, 550, y)
    y -= 15

    who_limits = {
        'aluminium': 0.2, 'ammonia': 1.5, 'arsenic': 0.01, 'barium': 0.7,
        'cadmium': 0.003, 'chloramine': 3, 'chromium': 0.05, 'copper': 2,
        'flouride': 1.5, 'bacteria': 0, 'viruses': 0, 'lead': 0.01,
        'nitrates': 50, 'nitrites': 3, 'mercury': 0.006, 'perchlorate': 0.07,
        'radium': 0.001, 'selenium': 0.04, 'silver': 0.1, 'uranium': 0.03
    }

    units = {
        'aluminium': 'mg/L', 'ammonia': 'mg/L', 'arsenic': 'mg/L', 'barium': 'mg/L',
        'cadmium': 'mg/L', 'chloramine': 'mg/L', 'chromium': 'mg/L', 'copper': 'mg/L',
        'flouride': 'mg/L', 'bacteria': 'CFU/mL', 'viruses': 'PFU/mL', 'lead': 'mg/L',
        'nitrates': 'mg/L', 'nitrites': 'mg/L', 'mercury': 'mg/L', 'perchlorate': 'mg/L',
        'radium': 'Bq/L', 'selenium': 'mg/L', 'silver': 'mg/L', 'uranium': 'mg/L'
    }

    c.setFont("Helvetica", 10)
    for key, value in form_data.items():
        if y < 80:
            c.showPage()
            y = 800
        val = float(value)
        limit = who_limits[key]
        status = "\u2714 Safe" if val <= limit else "\u274C Unsafe"

        c.drawString(50, y, f"{key.capitalize()}")
        c.drawString(200, y, f"{val} {units[key]}")
        c.drawString(320, y, f"{limit} {units[key]}")
        c.drawString(440, y, status)
        y -= 18

    if y < 160:
        c.showPage()
        y = 800

    y -= 10
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "Prediction Summary")
    y -= 20

    c.setFont("Helvetica", 10)
    c.drawString(50, y, f"Prediction: Water is {prediction}")
    y -= 20

    if prediction == "Safe":
        c.drawString(50, y, "\u2705 This water meets WHO drinking standards.")
    else:
        c.drawString(50, y, "\u26A0\uFE0F Unsafe for drinking. Recommended Actions:")
        y -= 15
        recommendations = [
            "\u2022 Use filtration (RO/UV/Carbon)",
            "\u2022 Boil before consumption",
            "\u2022 Conduct periodic water testing",
            "\u2022 Contact authorities for treatment"
        ]
        for item in recommendations:
            c.drawString(70, y, item)
            y -= 15

    c.setFont("Helvetica-Oblique", 8)
    c.drawString(50, 30, "Confidential Report - Generated by AquaSense")

    c.save()
    buffer.seek(0)
    return send_file(buffer, as_attachment=True, download_name="AquaSense_Professional_Report.pdf", mimetype='application/pdf')

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect('/login')

if __name__ == '__main__':
    app.run(debug=True)
