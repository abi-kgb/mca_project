from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_pymongo import PyMongo
from werkzeug.security import generate_password_hash, check_password_hash
from bson.objectid import ObjectId
import random
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET", "secret123")

# MongoDB connection
app.config["MONGO_URI"] = os.getenv("MONGO_URI", "mongodb://localhost:27017/mca_app")
mongo = PyMongo(app)
db = mongo.db

# Temporary storage for OTPs
otp_store = {}

# Home / student form QR link
@app.route('/', methods=['GET', 'POST'])
def student_form():
    if request.method == 'POST':
        student = {
            "full_name": request.form['full_name'],
            "email": request.form['email'],
            "phone": request.form['phone'],
            "qualification": request.form['qualification'],
            "year_applied": int(request.form['year_applied'])
        }
        db.students.insert_one(student)
        flash("Application submitted successfully!")
        return redirect(url_for('student_form'))
    return render_template('student_form.html', title="MCA Registration")

# Admin Registration
@app.route('/admin_register', methods=['GET', 'POST'])
def admin_register():
    if request.method == 'POST':
        email = request.form['email'].lower()
        if not email.endswith("@adhiyamaan.in"):
            flash("Only @adhiyamaan.in email allowed!")
            return redirect(url_for('admin_register'))
        if db.admins.find_one({"email": email}):
            flash("Email already registered. Please login.")
            return redirect(url_for('admin_login'))

        otp = str(random.randint(100000, 999999))
        otp_store[email] = otp
        print(f"OTP for {email}: {otp}")  # OTP in console
        session['pending_email'] = email
        flash("OTP generated! Check console.")
        return redirect(url_for('admin_verify'))
    return render_template('admin_register.html', title="Admin Register")

# OTP verification
@app.route('/admin_verify', methods=['GET', 'POST'])
def admin_verify():
    email = session.get('pending_email')
    if not email:
        return redirect(url_for('admin_register'))
    if request.method == 'POST':
        otp_input = request.form['otp']
        password = request.form['password']
        if otp_store.get(email) == otp_input:
            password_hash = generate_password_hash(password)
            db.admins.insert_one({
                "email": email,
                "password_hash": password_hash,
                "is_verified": True
            })
            otp_store.pop(email)
            session.pop('pending_email')
            flash("Admin registered successfully!")
            return redirect(url_for('admin_login'))
        else:
            flash("Invalid OTP!")
    return render_template('admin_verify.html', title="Verify OTP")

# Admin Login
@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        email = request.form['email'].lower()
        password = request.form['password']
        admin = db.admins.find_one({"email": email})
        if admin and check_password_hash(admin['password_hash'], password):
            session['admin_email'] = email
            return redirect(url_for('dashboard'))
        flash("Invalid credentials!")
    return render_template('admin_login.html', title="Admin Login")

# Admin Dashboard
@app.route('/dashboard')
def dashboard():
    if 'admin_email' not in session:
        return redirect(url_for('admin_login'))
    students = list(db.students.find())
    return render_template('dashboard.html', students=students, title="Dashboard")

# Delete student
@app.route('/delete/<id>')
def delete(id):
    if 'admin_email' not in session:
        return redirect(url_for('admin_login'))
    db.students.delete_one({"_id": ObjectId(id)})
    flash("Student deleted!")
    return redirect(url_for('dashboard'))

# Logout
@app.route('/logout')
def logout():
    session.pop('admin_email', None)
    flash("Logged out!")
    return redirect(url_for('admin_login'))

if __name__ == '__main__':
    app.run(debug=True)
