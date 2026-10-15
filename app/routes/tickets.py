from flask import Blueprint, render_template, request, redirect, url_for, session, flash, g, abort
from app.database import get_db
from app.routes.auth import login_required, admin_required

tickets_bp = Blueprint('tickets', __name__)

@tickets_bp.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('tickets.dashboard'))
    return render_template('index.html')

@tickets_bp.route('/dashboard')
@login_required
def dashboard():
    db = get_db()
    status_filter = request.args.get('status', 'all')
    category_filter = request.args.get('category', 'all')

    query = """
        SELECT t.*, u.username as author_name, a.username as assignee_name
        FROM tickets t
        JOIN users u ON t.author_id = u.id
        LEFT JOIN users a ON t.assigned_to = a.id
    """
    conditions = []
    params = []

    # If regular user, only show their own tickets on the dashboard
    if session.get('role') != 'admin':
        conditions.append("t.author_id = ?")
        params.append(session['user_id'])

    if status_filter != 'all':
        conditions.append("t.status = ?")
        params.append(status_filter)

    if category_filter != 'all':
        conditions.append("t.category = ?")
        params.append(category_filter)

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += " ORDER BY t.created_at DESC;"
    tickets = db.execute(query, params).fetchall()

    # Metric counts
    counts = {
        'total': db.execute("SELECT COUNT(*) FROM tickets;").fetchone()[0],
        'open': db.execute("SELECT COUNT(*) FROM tickets WHERE status = 'Open';").fetchone()[0],
        'in_progress': db.execute("SELECT COUNT(*) FROM tickets WHERE status = 'In Progress';").fetchone()[0],
        'resolved': db.execute("SELECT COUNT(*) FROM tickets WHERE status IN ('Resolved', 'Closed');").fetchone()[0]
    }

    return render_template(
        'dashboard.html',
        tickets=tickets,
        counts=counts,
        status_filter=status_filter,
        category_filter=category_filter
    )

@tickets_bp.route('/tickets/new', methods=['GET', 'POST'])
@login_required
def create_ticket():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        category = request.form.get('category', 'General Support')
        priority = request.form.get('priority', 'Medium')
        description = request.form.get('description', '').strip()

        if not title or not description:
            flash("Title and description are required.", "danger")
            return render_template('create_ticket.html')

        db = get_db()
        cursor = db.execute("""
            INSERT INTO tickets (title, category, priority, status, description, author_id)
            VALUES (?, ?, ?, 'Open', ?, ?);
        """, (title, category, priority, description, session['user_id']))
        ticket_id = cursor.lastrowid
        db.commit()

        flash(f"Ticket #{ticket_id} created successfully.", "success")
        return redirect(url_for('tickets.ticket_detail', ticket_id=ticket_id))

    return render_template('create_ticket.html')

@tickets_bp.route('/tickets/<int:ticket_id>')
@login_required
def ticket_detail(ticket_id):
    db = get_db()
    ticket = db.execute("""
        SELECT t.*, u.username as author_name, u.email as author_email, u.department,
               a.username as assignee_name
        FROM tickets t
        JOIN users u ON t.author_id = u.id
        LEFT JOIN users a ON t.assigned_to = a.id
        WHERE t.id = ?;
    """, (ticket_id,)).fetchone()

    if not ticket:
        flash("Ticket not found.", "warning")
        return redirect(url_for('tickets.dashboard'))

    # Fetch comments (Includes deliberate stored script content rendered with | safe)
    comments = db.execute("""
        SELECT c.*, u.username as author_name, u.role as author_role
        FROM comments c
        JOIN users u ON c.author_id = u.id
        WHERE c.ticket_id = ?
        ORDER BY c.created_at ASC;
    """, (ticket_id,)).fetchall()

    return render_template('ticket_detail.html', ticket=ticket, comments=comments)

@tickets_bp.route('/tickets/<int:ticket_id>/comment', methods=['POST'])
@login_required
def add_comment(ticket_id):
    comment_text = request.form.get('comment', '').strip()
    if not comment_text:
        flash("Comment cannot be empty.", "warning")
        return redirect(url_for('tickets.ticket_detail', ticket_id=ticket_id))

    db = get_db()
    # Deliberate Stored XSS vulnerability: comment saved raw and later rendered with safe filter
    db.execute("""
        INSERT INTO comments (ticket_id, author_id, comment)
        VALUES (?, ?, ?);
    """, (ticket_id, session['user_id'], comment_text))
    db.commit()

    flash("Comment added to ticket thread.", "success")
    return redirect(url_for('tickets.ticket_detail', ticket_id=ticket_id))

@tickets_bp.route('/tickets/<int:ticket_id>/status', methods=['POST'])
@admin_required
def update_status(ticket_id):
    new_status = request.form.get('status')
    if new_status in ['Open', 'In Progress', 'Resolved', 'Closed']:
        db = get_db()
        db.execute("UPDATE tickets SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (new_status, ticket_id))
        db.commit()
        flash(f"Ticket #{ticket_id} status updated to {new_status}.", "success")
    return redirect(url_for('tickets.ticket_detail', ticket_id=ticket_id))

@tickets_bp.route('/admin')
@admin_required
def admin_panel():
    db = get_db()
    users = db.execute("SELECT id, username, email, role, department, created_at FROM users ORDER BY id ASC;").fetchall()
    logs = db.execute("SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT 25;").fetchall()
    all_tickets = db.execute("""
        SELECT t.*, u.username as author_name
        FROM tickets t
        JOIN users u ON t.author_id = u.id
        ORDER BY t.created_at DESC;
    """).fetchall()

    return render_template('admin.html', users=users, logs=logs, all_tickets=all_tickets)
