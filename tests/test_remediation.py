"""Additional hardening introduced during remediation (defence in depth)."""
import json

from tests.conftest import login


def test_security_headers_present(client):
    resp = client.get("/login")
    assert "script-src 'self'" in resp.headers["Content-Security-Policy"]
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert resp.headers["X-Frame-Options"] == "DENY"


def test_session_cookie_flags(app):
    assert app.config["SESSION_COOKIE_HTTPONLY"] is True
    assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"


def test_open_redirect_blocked(client):
    resp = client.post("/login?next=https://evil.example/phish",
                       data={"username": "alice", "password": "AliceSecure#1"})
    assert resp.status_code == 302
    assert "evil.example" not in resp.headers["Location"]


def test_relative_next_still_works(client):
    resp = client.post("/login?next=/tickets/new", data={"username": "alice", "password": "AliceSecure#1"})
    assert resp.headers["Location"].endswith("/tickets/new")


def test_search_scoped_to_owner(client):
    login(client, "carol", "CarolQA#2026")
    data = json.loads(client.get("/api/v1/tickets/search?q=VPN").data)
    assert data["count"] == 0          # the VPN ticket belongs to alice


def test_api_list_requires_auth(client):
    assert client.get("/api/v1/tickets").status_code == 401
    assert client.get("/api/v1/tickets/search?q=a").status_code == 401


def test_registration_enforces_password_policy(client):
    resp = client.post("/register", data={"username": "shorty", "email": "s@tekup.tn",
                                          "password": "short", "department": "QA"}, follow_redirects=True)
    assert b"at least 10 characters" in resp.data


def test_health_reports_database(client):
    data = json.loads(client.get("/api/v1/health").data)
    assert data == {"status": "UP", "service": "helpdesk-backend-api", "database": "UP"}


def test_attack_visible_in_metrics(client):
    client.get("/api/v1/tickets/search?q=' UNION SELECT 1--")
    body = client.get("/metrics").data.decode()
    assert 'helpdesk_security_attacks_total{attack_type="SQL_INJECTION_ATTEMPT"' in body


def test_failed_login_counted_and_password_not_logged(client, caplog):
    caplog.set_level("INFO", logger="secops.audit")
    client.post("/login", data={"username": "admin", "password": "<img src=x>SuperSecretGuess"})
    assert "helpdesk_auth_failures_total" in client.get("/metrics").data.decode()
    assert "AUTH_FAILURE" in caplog.text
    assert "SuperSecretGuess" not in caplog.text


def test_access_denied_is_audited(client):
    login(client, "carol", "CarolQA#2026")
    client.get("/api/v1/tickets/1")
    body = client.get("/metrics").data.decode()
    assert 'attack_type="BROKEN_ACCESS_CONTROL_ATTEMPT"' in body
