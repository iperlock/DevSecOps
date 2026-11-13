from flask import Blueprint, request, jsonify, current_app, session
from app.database import get_db
import platform
import os
import sys

api_bp = Blueprint('api', __name__, url_prefix='/api/v1')

@api_bp.route('/health')
def health_check():
    """Kubernetes liveness and readiness probe endpoint."""
    return jsonify({
        "status": "UP",
        "service": "helpdesk-backend-api",
        "version": "1.0.0",
        "environment": "production" if not current_app.config.get('DEBUG') else "development",
        "remediation_active": current_app.config.get('SECURITY_PATCH_ENABLED', False)
    }), 200

# ============================================================================
# VULN-01: SQL INJECTION (OWASP Top 10 - A03:2021 Injection)
# Cause: Unsanitized raw user input directly concatenated into SQL query string
# Impact: Complete database extraction, authentication bypass, data exfiltration
# ============================================================================
@api_bp.route('/tickets/search', methods=['GET'])
def search_tickets():
    query = request.args.get('q', '').strip()
    if not query:
        return jsonify({"error": "Query parameter 'q' is required"}), 400

    db = get_db()
    is_patched = current_app.config.get('SECURITY_PATCH_ENABLED', False)

    if is_patched:
        # SECURE REMEDIATION: Parameterized queries prevent SQL syntax manipulation
        cursor = db.execute(
            "SELECT id, title, category, priority, status, description FROM tickets WHERE title LIKE ? OR description LIKE ?;",
            (f"%{query}%", f"%{query}%")
        )
        results = [dict(row) for row in cursor.fetchall()]
        return jsonify({
            "query": query,
            "count": len(results),
            "results": results,
            "security": "parameterized_safe"
        }), 200
    else:
        # VULNERABLE CODE: Direct string concatenation instead of parameterized placeholders (?)
        try:
            raw_sql = f"SELECT id, title, category, priority, status, description FROM tickets WHERE title LIKE '%{query}%' OR description LIKE '%{query}%';"
            cursor = db.execute(raw_sql)
            results = [dict(row) for row in cursor.fetchall()]
            return jsonify({
                "query": query,
                "count": len(results),
                "results": results
            }), 200
        except Exception as e:
            # Verbose error returned (Aids SQLi exploration)
            return jsonify({"error": str(e), "executed_query": raw_sql}), 500

# ============================================================================
# VULN-03: BROKEN ACCESS CONTROL / IDOR (OWASP Top 10 - A01:2021 Broken Access Control)
# Cause: Insecure Direct Object Reference; missing authorization check on resource owner
# Impact: Unauthorized disclosure of other users' sensitive support tickets
# ============================================================================
@api_bp.route('/tickets/<int:ticket_id>', methods=['GET'])
def api_get_ticket(ticket_id):
    db = get_db()
    is_patched = current_app.config.get('SECURITY_PATCH_ENABLED', False)

    ticket = db.execute("""
        SELECT t.*, u.username as author_name, u.email as author_email
        FROM tickets t
        JOIN users u ON t.author_id = u.id
        WHERE t.id = ?;
    """, (ticket_id,)).fetchone()

    if not ticket:
        return jsonify({"error": "Ticket not found"}), 404

    if is_patched:
        # SECURE REMEDIATION: Verify session authentication and ownership / role
        user_id = session.get('user_id')
        role = session.get('role')
        if not user_id:
            return jsonify({"error": "Authentication required to access this resource"}), 401
        if ticket['author_id'] != user_id and role != 'admin':
            return jsonify({"error": "Forbidden: You do not have permission to view this ticket"}), 403

    return jsonify({"ticket": dict(ticket)}), 200

# ============================================================================
# VULN-04: SECURITY MISCONFIGURATION / INFO DISCLOSURE (OWASP A05:2021)
# Cause: Publicly accessible diagnostic endpoint leaking internal configs and keys
# Impact: Information gathering vector for attackers (paths, environment, mock keys)
# ============================================================================
@api_bp.route('/system/debug', methods=['GET'])
def system_debug():
    is_patched = current_app.config.get('SECURITY_PATCH_ENABLED', False)

    if is_patched:
        # SECURE REMEDIATION: Require admin role and mask all sensitive configuration variables
        if not session.get('user_id') or session.get('role') != 'admin':
            return jsonify({"error": "Forbidden: Administrative access required"}), 403
        return jsonify({
            "app_name": current_app.config.get("APP_NAME"),
            "status": "OPERATIONAL",
            "environment": "hardened-production",
            "debug_mode": False
        }), 200

    # VULNERABLE CODE: Sensitive configuration and internal environment exposed without authentication
    debug_info = {
        "app_name": current_app.config.get("APP_NAME"),
        "debug_mode": current_app.config.get("DEBUG"),
        "python_version": sys.version,
        "platform": platform.platform(),
        "database_path": current_app.config.get("DATABASE_PATH"),
        "internal_api_key": current_app.config.get("INTERNAL_API_KEY"),
        "secret_key_preview": current_app.config.get("SECRET_KEY")[:8] + "...",
        "environment_variables": {k: v for k, v in os.environ.items() if "PATH" not in k and "TEMP" not in k}
    }
    return jsonify(debug_info), 200

@api_bp.route('/tickets', methods=['GET'])
def api_list_tickets():
    db = get_db()
    tickets = db.execute("SELECT id, title, category, priority, status, created_at FROM tickets ORDER BY id ASC;").fetchall()
    return jsonify({"tickets": [dict(t) for t in tickets]}), 200
