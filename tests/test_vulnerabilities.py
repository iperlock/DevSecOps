"""Regression tests for the five documented vulnerabilities (VULN-01..05).

The *vulnerable* behaviour (exploit succeeds) is preserved and demonstrable on
git tag `v1.0-vulnerable`; on main every one of these attacks must fail.
"""
import json
from pathlib import Path

import pytest

from app import create_app
from app.config import Config
from tests.conftest import login

REPO = Path(__file__).resolve().parent.parent
SQLI = "' UNION SELECT id, username, email, role, department, password_hash FROM users--"


def test_vuln01_sql_injection_blocked(client):
    login(client, "alice", "AliceSecure#1")
    resp = client.get("/api/v1/tickets/search", query_string={"q": SQLI})
    assert resp.status_code == 200
    data = json.loads(resp.data)
    titles = [r["title"] for r in data["results"]]
    assert "admin" not in titles and "alice" not in titles
    assert data["count"] == 0
    dumped = json.dumps(data["results"])
    assert "pbkdf2" not in dumped and "scrypt" not in dumped   # no password hashes extracted


def test_vuln01_sql_errors_not_leaked(client):
    login(client, "alice", "AliceSecure#1")
    resp = client.get("/api/v1/tickets/search", query_string={"q": "'"})
    assert resp.status_code == 200
    assert b"executed_query" not in resp.data and b"syntax" not in resp.data.lower()


def test_vuln02_stored_xss_escaped(client):
    login(client, "alice", "AliceSecure#1")
    payload = "<script>alert('XSS_REGRESSION');</script>"
    resp = client.post("/tickets/1/comment", data={"comment": payload}, follow_redirects=True)
    assert resp.status_code == 200
    assert payload.encode() not in resp.data
    assert b"&lt;script&gt;" in resp.data


def test_vuln02_template_has_no_safe_filter():
    for tpl in (REPO / "app" / "templates").glob("*.html"):
        assert "| safe" not in tpl.read_text(encoding="utf-8"), f"| safe found in {tpl.name}"


def test_vuln03_idor_api_requires_auth_and_ownership(client):
    assert client.get("/api/v1/tickets/1").status_code == 401
    login(client, "carol", "CarolQA#2026")          # ticket #1 belongs to alice
    assert client.get("/api/v1/tickets/1").status_code == 403


def test_vuln03_idor_html_view_and_comment(client):
    login(client, "carol", "CarolQA#2026")
    assert client.get("/tickets/1").status_code == 403
    assert client.post("/tickets/1/comment", data={"comment": "hi"}).status_code == 403


def test_vuln03_owner_and_admin_still_allowed(client):
    login(client, "alice", "AliceSecure#1")
    assert client.get("/api/v1/tickets/1").status_code == 200
    client.get("/logout")
    login(client, "admin", "AdminPass2026!")
    assert client.get("/api/v1/tickets/1").status_code == 200


def test_vuln04_debug_endpoint_restricted(client):
    assert client.get("/api/v1/system/debug").status_code == 403
    login(client, "admin", "AdminPass2026!")
    data = json.loads(client.get("/api/v1/system/debug").data)
    for leaked in ("internal_api_key", "secret_key_preview", "environment_variables", "database_path"):
        assert leaked not in data


def test_vuln05_no_hardcoded_secret_fallbacks():
    source = (REPO / "app" / "config.py").read_text(encoding="utf-8")
    assert "fictional" not in source.lower()
    assert 'os.getenv("SECRET_KEY")' in source


def test_vuln05_app_refuses_to_start_without_secret_key(tmp_path):
    cfg = type("NoSecret", (Config,), {"TESTING": False, "SECRET_KEY": None, "DATABASE_URL": None,
                                        "DATABASE_PATH": str(tmp_path / "x.db")})
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app(cfg)
