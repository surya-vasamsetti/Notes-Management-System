# app.py — NoteVault Flask Application
from flask import Flask, render_template, request, redirect, session, flash, url_for
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash
import os

# --------------------
# App Initialization
# --------------------
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-in-production")

# --------------------
# Database Connection
# --------------------
def get_db_connection():
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="Suryateja@02438",        # change to your MySQL password
        database="notesdb"
    )
    return conn

# --------------------
# Home
# --------------------
@app.route('/')
def home():
    if 'user_id' in session:
        return redirect('/viewall')
    return redirect('/login')

# --------------------
# Register
# --------------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        email    = request.form['email'].strip()
        password = request.form['password']

        if not username or not email or not password:
            flash("Please fill all fields.", "danger")
            return redirect('/register')

        hashed_pw = generate_password_hash(password)
        conn = get_db_connection()
        cur  = conn.cursor()

        cur.execute("SELECT id FROM users WHERE username = %s", (username,))
        if cur.fetchone():
            cur.close(); conn.close()
            flash("Username already taken. Choose another.", "danger")
            return redirect('/register')

        cur.execute(
            "INSERT INTO users (username, email, password) VALUES (%s, %s, %s)",
            (username, email, hashed_pw)
        )
        conn.commit()
        cur.close(); conn.close()

        flash("Registration successful! You can now log in.", "success")
        return redirect('/login')

    return render_template('register.html')

# --------------------
# Login
# --------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']

        if not username or not password:
            flash("Please enter username and password.", "danger")
            return redirect('/login')

        conn = get_db_connection()
        cur  = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM users WHERE username = %s", (username,))
        user = cur.fetchone()
        cur.close(); conn.close()

        if user and check_password_hash(user['password'], password):
            session['user_id']  = user['id']
            session['username'] = user['username']
            flash(f"Welcome back, {user['username']}!", "success")
            return redirect('/viewall')
        else:
            flash("Invalid username or password.", "danger")
            return redirect('/login')

    return render_template('login.html')

# --------------------
# Logout
# --------------------
@app.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect('/login')

# --------------------
# Add Note
# --------------------
@app.route('/addnote', methods=['GET', 'POST'])
def addnote():
    if 'user_id' not in session:
        flash("Please login first.", "warning")
        return redirect('/login')

    if request.method == 'POST':
        title   = request.form['title'].strip()
        content = request.form['content'].strip()
        user_id = session['user_id']

        if not title or not content:
            flash("Title and content cannot be empty.", "danger")
            return redirect('/addnote')

        conn = get_db_connection()
        cur  = conn.cursor()
        cur.execute(
            "INSERT INTO notes (title, content, user_id) VALUES (%s, %s, %s)",
            (title, content, user_id)
        )
        conn.commit()
        cur.close(); conn.close()

        flash("Note added successfully.", "success")
        return redirect('/viewall')

    return render_template('addnote.html')

# --------------------
# View All Notes
# --------------------
@app.route('/viewall')
def viewall():
    if 'user_id' not in session:
        return redirect('/login')

    user_id = session['user_id']
    conn = get_db_connection()
    cur  = conn.cursor(dictionary=True)
    cur.execute(
        "SELECT id, title, content, created_at FROM notes WHERE user_id = %s ORDER BY created_at DESC",
        (user_id,)
    )
    notes = cur.fetchall()
    cur.close(); conn.close()

    return render_template('viewnotes.html', notes=notes)

# --------------------
# View Single Note
# --------------------
# @app.route('/viewnotes/<int:note_id>')
# def viewnotes(note_id):
#     if 'user_id' not in session:
#         return redirect('/login')

#     user_id = session['user_id']
#     conn = get_db_connection()
#     cur  = conn.cursor(dictionary=True)
#     cur.execute(
#         "SELECT id, title, content, created_at FROM notes WHERE id = %s AND user_id = %s",
#         (note_id, user_id)
#     )
#     note = cur.fetchone()
#     cur.close(); conn.close()

#     if not note:
#         flash("You don't have access to this note.", "danger")
#         return redirect('/viewall')

#     return render_template('singlenote.html', note=note)


@app.route('/viewnotes/<int:note_id>')
def viewnotes(note_id):
    if 'user_id' not in session:
        return redirect('/login')

    user_id = session['user_id']
    conn = get_db_connection()
    cur  = conn.cursor(dictionary=True, buffered=True)
    cur.execute(
        "SELECT id, title, content, created_at FROM notes WHERE id = %s AND user_id = %s",
        (note_id, user_id)
    )
    note = cur.fetchone()
    cur.close()

    if not note:
        conn.close()
        flash("You don't have access to this note.", "danger")
        return redirect('/viewall')
    return render_template('singlenote.html', note=note)

# --------------------
# Update Note
# --------------------
@app.route('/updatenote/<int:note_id>', methods=['GET', 'POST'])
def updatenote(note_id):
    if 'user_id' not in session:
        return redirect('/login')

    user_id = session['user_id']
    conn = get_db_connection()
    cur  = conn.cursor(dictionary=True)
    cur.execute(
        "SELECT id, title, content FROM notes WHERE id = %s AND user_id = %s",
        (note_id, user_id)
    )
    note = cur.fetchone()

    if not note:
        cur.close(); conn.close()
        flash("You are not authorized to edit this note.", "danger")
        return redirect('/viewall')

    if request.method == 'POST':
        title   = request.form['title'].strip()
        content = request.form['content'].strip()

        if not title or not content:
            flash("Title and content cannot be empty.", "danger")
            return redirect(url_for('updatenote', note_id=note_id))

        cur.execute(
            "UPDATE notes SET title = %s, content = %s WHERE id = %s AND user_id = %s",
            (title, content, note_id, user_id)
        )
        conn.commit()
        cur.close(); conn.close()
        flash("Note updated successfully.", "success")
        return redirect('/viewall')

    cur.close(); conn.close()
    return render_template('updatenote.html', note=note)

# --------------------
# Delete Note
# --------------------
@app.route('/deletenote/<int:note_id>', methods=['POST'])
def deletenote(note_id):
    if 'user_id' not in session:
        return redirect('/login')

    user_id = session['user_id']
    conn = get_db_connection()
    cur  = conn.cursor()
    cur.execute(
        "DELETE FROM notes WHERE id = %s AND user_id = %s",
        (note_id, user_id)
    )
    conn.commit()
    cur.close(); conn.close()
    flash("Note deleted.", "info")
    return redirect('/viewall')

# --------------------
# Search Notes
# --------------------
@app.route('/search_notes')
def search_notes():
    if 'user_id' not in session:
        return redirect('/login')

    query   = request.args.get('query', '').strip()
    user_id = session['user_id']

    conn = get_db_connection()
    cur  = conn.cursor(dictionary=True)

    like_q = f"%{query}%"
    cur.execute(
        """SELECT id, title, content, created_at
           FROM notes
           WHERE user_id = %s AND (title LIKE %s OR content LIKE %s)
           ORDER BY created_at DESC""",
        (user_id, like_q, like_q)
    )
    notes = cur.fetchall()
    cur.close(); conn.close()

    return render_template('viewnotes.html', notes=notes)

# --------------------
# Profile — View & Update Info
# --------------------
@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user_id' not in session:
        return redirect('/login')

    user_id = session['user_id']
    conn = get_db_connection()
    cur  = conn.cursor(dictionary=True)

    if request.method == 'GET':
        cur.execute("SELECT username, email FROM users WHERE id = %s", (user_id,))
        user = cur.fetchone()
        cur.close(); conn.close()
        return render_template('profile.html', user=user)

    # POST — update username & email
    username = request.form['username'].strip()
    email    = request.form['email'].strip()

    if not username or not email:
        flash("All fields are required.", "danger")
        return redirect('/profile')

    # Check if new username is already taken by someone else
    cur.execute("SELECT id FROM users WHERE username = %s AND id != %s", (username, user_id))
    if cur.fetchone():
        cur.close(); conn.close()
        flash("Username already taken. Choose another.", "danger")
        return redirect('/profile')

    cur.execute(
        "UPDATE users SET username = %s, email = %s WHERE id = %s",
        (username, email, user_id)
    )
    conn.commit()
    cur.close(); conn.close()

    session['username'] = username
    flash("Profile updated successfully!", "success")
    return redirect('/profile')

# --------------------
# Change Password
# --------------------
@app.route('/change_password', methods=['POST'])
def change_password():
    if 'user_id' not in session:
        return redirect('/login')

    user_id          = session['user_id']
    current_password = request.form['current_password']
    new_password     = request.form['new_password']
    confirm_password = request.form['confirm_password']

    if not current_password or not new_password or not confirm_password:
        flash("All password fields are required.", "danger")
        return redirect('/profile')

    if new_password != confirm_password:
        flash("New passwords do not match.", "danger")
        return redirect('/profile')

    if len(new_password) < 6:
        flash("New password must be at least 6 characters.", "warning")
        return redirect('/profile')

    conn = get_db_connection()
    cur  = conn.cursor(dictionary=True)
    cur.execute("SELECT password FROM users WHERE id = %s", (user_id,))
    user = cur.fetchone()

    if not user or not check_password_hash(user['password'], current_password):
        cur.close(); conn.close()
        flash("Current password is incorrect.", "danger")
        return redirect('/profile')

    new_hashed = generate_password_hash(new_password)
    cur.execute("UPDATE users SET password = %s WHERE id = %s", (new_hashed, user_id))
    conn.commit()
    cur.close(); conn.close()

    flash("Password updated successfully!", "success")
    return redirect('/profile')

# --------------------
# Run App
# --------------------
if __name__ == '__main__':
    app.run(debug=True)