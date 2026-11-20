from flask import Blueprint, request, jsonify, current_app, session

from app.database import get_db
from app.metrics import record_security_event

api_bp = Blueprint("api", __name__, url_prefix="/api/v1")

MAX_QUERY_LENGTH = 100


def _api_login_required():
    """Return an error response tuple if the caller has no session, else None."""
    if not session.get("user_id"):
        return jsonify({"error": "Authentication required"}), 401
    return None


@api_bp.route("/live")
def liveness():
    """Liveness probe: the process is up (does not depend on the database)."""
    return jsonify({"status": "ALIVE"}), 200


@api_bp.route("/health")
def health_check():
    """Liveness/readiness probe. Reports DB reachability, nothing sensitive."""
    try:
        get_db().execute("SELECT 1;").fetchone()
        return jsonify({"status": "UP", "service": "helpdesk-backend-api", "database": "UP"}), 200
    except Exception:  # noqa: BLE001 - never leak driver errors
        current_app.logger.warning("health check: database unreachable")
        return jsonify({"status": "DEGRADED", "service": "helpdesk-backend-api", "database": "DOWN"}), 503


# ============================================================================
# VULN-01 REMEDIATED - SQL Injection (OWASP A03:2021)
# Fix: parameterised query (user input never concatenated into SQL), input
# length limit, generic error messages, results scoped to the caller.
# ============================================================================
@api_bp.route("/tickets/search", methods=["GET"])
def search_tickets():
    denied = _api_login_required()
    if denied:
        return denied

    query = request.args.get("q", "").strip()
    if not query:
        return jsonify({"error": "Query parameter 'q' is required"}), 400
    if len(query) > MAX_QUERY_LENGTH:
        return jsonify({"error": f"Query too long (max {MAX_QUERY_LENGTH} characters)"}), 400

    like = f"%{query}%"
    sql = ("SELECT id, title, category, priority, status FROM tickets "
           "WHERE (title LIKE ? OR description LIKE ?)")
    params = [like, like]
    if session.get("role") != "admin":
        sql += " AND author_id = ?"
        params.append(session["user_id"])
    sql += " ORDER BY id ASC;"

    results = [dict(row) for row in get_db().execute(sql, params).fetchall()]
    return jsonify({"query": query, "count": len(results), "results": results}), 200


# ============================================================================
# VULN-03 REMEDIATED - Broken Access Control / IDOR (OWASP A01:2021)
# Fix: authentication + object-level authorisation (owner or admin).
# Denied attempts are logged and counted as a security event.
# ============================================================================
@api_bp.route("/tickets/<int:ticket_id>", methods=["GET"])
def api_get_ticket(ticket_id):
    denied = _api_login_required()
    if denied:
        return denied

    ticket = get_db().execute("""
        SELECT t.id, t.title, t.category, t.priority, t.status, t.description,
               t.author_id, t.assigned_to, t.created_at, t.updated_at,
               u.username AS author_name
        FROM tickets t
        JOIN users u ON t.author_id = u.id
        WHERE t.id = ?;
    """, (ticket_id,)).fetchone()

    if not ticket:
        return jsonify({"error": "Ticket not found"}), 404
    if ticket["author_id"] != session["user_id"] and session.get("role") != "admin":
        record_security_event("BROKEN_ACCESS_CONTROL_ATTEMPT",
                              {"resource": "ticket", "ticket_id": ticket_id})
        return jsonify({"error": "Forbidden"}), 403

    return jsonify({"ticket": dict(ticket)}), 200


@api_bp.route("/tickets", methods=["GET"])
def api_list_tickets():
    denied = _api_login_required()
    if denied:
        return denied
    sql = "SELECT id, title, category, priority, status, created_at FROM tickets"
    params = []
    if session.get("role") != "admin":
        sql += " WHERE author_id = ?"
        params.append(session["user_id"])
    sql += " ORDER BY id ASC;"
    rows = get_db().execute(sql, params).fetchall()
    return jsonify({"tickets": [dict(t) for t in rows]}), 200


# ============================================================================
# VULN-04 REMEDIATED - Security Misconfiguration / Info Disclosure (OWASP A05)
# Fix: admin-only, no keys / env vars / paths / versions in the response.
# ============================================================================
@api_bp.route("/system/debug", methods=["GET"])
def system_debug():
    if not session.get("user_id") or session.get("role") != "admin":
        return jsonify({"error": "Forbidden: administrative access required"}), 403
    return jsonify({
        "app_name": current_app.config.get("APP_NAME"),
        "status": "OPERATIONAL",
        "debug_mode": bool(current_app.config.get("DEBUG")),
        "database_backend": "postgresql" if current_app.config.get("DATABASE_URL") else "sqlite",
    }), 200
