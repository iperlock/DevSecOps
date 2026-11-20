import re
from functools import wraps
from urllib.parse import urlparse

from flask import Blueprint, render_template, request, redirect, url_for, session, flash, g
from werkzeug.security import check_password_hash, generate_password_hash

from app.database import get_db
from app.metrics import record_auth_failure

USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}\.[A-Za-z]{2,}$")
MIN_PASSWORD_LENGTH = 10

auth_bp = Blueprint('auth', __name__)


def audit(action, details, user_id=None):
    """Append an entry to the audit log (no passwords or secrets, ever)."""
    db = get_db()
    db.execute(
        "INSERT INTO audit_logs (user_id, action, ip_address, details) VALUES (?, ?, ?, ?);",
        (user_id if user_id is not None else session.get('user_id'), action, request.remote_addr, details)
    )
    db.commit()


def _safe_next(target):
    """Only allow same-site relative redirects (prevents open redirect)."""
    if not target:
        return None
    parsed = urlparse(target)
    if parsed.scheme or parsed.netloc or not target.startswith('/') or target.startswith('//'):
        return None
    return target

def login_required(view):
    """Decorator ensuring a route requires an authenticated session."""
    @wraps(view)
    def wrapped_view(**kwargs):
        if 'user_id' not in session:
            flash("Please log in to access this resource.", "warning")
            return redirect(url_for('auth.login', next=request.full_path.rstrip('?')))
        return view(**kwargs)
    return wrapped_view

def admin_required(view):
    """Decorator ensuring a route requires an administrative role."""
    @wraps(view)
    def wrapped_view(**kwargs):
        if 'user_id' not in session:
            flash("Authentication required.", "warning")
            return redirect(url_for('auth.login'))
        if session.get('role') != 'admin':
            flash("Access denied: Administrative privileges required.", "danger")
            return redirect(url_for('tickets.dashboard'))
        return view(**kwargs)
    return wrapped_view

@auth_bp.before_app_request
def load_logged_in_user():
    """Load user record into request context g.user."""
    user_id = session.get('user_id')
    if user_id is None:
        g.user = None
    else:
        db = get_db()
        g.user = db.execute("SELECT * FROM users WHERE id = ?;", (user_id,)).fetchone()

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username = ? OR email = ?;", (username, username)).fetchone()

        if user and check_password_hash(user['password_hash'], password):
            session.clear()
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            session['email'] = user['email']

            audit("LOGIN_SUCCESS", f"User {user['username']} logged in", user_id=user['id'])

            flash(f"Welcome back, {user['username']}! Logged in as {user['role'].upper()}.", "success")
            next_url = _safe_next(request.args.get('next'))
            return redirect(next_url or url_for('tickets.dashboard'))

        record_auth_failure(username[:64])
        audit("LOGIN_FAILURE", f"Failed login for '{username[:64]}'", user_id=None)
        flash("Invalid credentials. Please verify your username and password.", "danger")

    return render_template('login.html')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        department = request.form.get('department', 'General')

        if not username or not email or not password:
            flash("All fields are required.", "danger")
            return render_template('register.html')
        if not USERNAME_RE.match(username) or not EMAIL_RE.match(email):
            flash("Invalid username (3-32 letters, digits, . _ -) or email address.", "danger")
            return render_template('register.html')
        if len(password) < MIN_PASSWORD_LENGTH:
            flash(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.", "danger")
            return render_template('register.html')
        department = department[:64]

        db = get_db()
        existing = db.execute("SELECT id FROM users WHERE username = ? OR email = ?;", (username, email)).fetchone()
        if existing:
            flash("Username or email already registered.", "warning")
            return render_template('register.html')

        db.execute(
            "INSERT INTO users (username, email, password_hash, role, department) VALUES (?, ?, ?, 'user', ?);",
            (username, email, generate_password_hash(password), department)
        )
        db.commit()
        flash("Registration successful. You can now log in.", "success")
        return redirect(url_for('auth.login'))

    return render_template('register.html')

@auth_bp.route('/logout')
def logout():
    if session.get('user_id'):
        audit("LOGOUT", f"User {session.get('username')} logged out")
    session.clear()
    flash("You have been securely logged out.", "info")
    return redirect(url_for('auth.login'))
