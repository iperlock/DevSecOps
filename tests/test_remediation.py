import pytest
from app import create_app
from app.config import Config
import tempfile
import os
import json

class RemediatedTestConfig(Config):
    TESTING = True
    DEBUG = False
    SECURITY_PATCH_ENABLED = True
    SECRET_KEY = "test-remediated-secure-key"
    INTERNAL_API_KEY = ""

@pytest.fixture
def client():
    db_fd, db_path = tempfile.mkstemp()
    RemediatedTestConfig.DATABASE_PATH = db_path
    app = create_app(RemediatedTestConfig)

    with app.test_client() as client:
        yield client

    os.close(db_fd)
    if os.path.exists(db_path):
        os.unlink(db_path)

def test_remediated_sql_injection_blocked(client):
    """Verify SQL injection fails to execute when security remediation is active."""
    sqli_payload = "' UNION SELECT id, username, email, role, department, password_hash FROM users--"
    resp = client.get(f'/api/v1/tickets/search?q={sqli_payload}')
    assert resp.status_code == 200
    data = json.loads(resp.data)
    assert data.get('security') == 'parameterized_safe'
    # No SQL injection extraction occurred
    assert data['count'] == 0

def test_remediated_stored_xss_escaped(client):
    """Verify stored XSS payload is safely escaped when remediation is active."""
    client.post('/login', data={'username': 'alice', 'password': 'AliceSecure#1'}, follow_redirects=True)

    xss_payload = "<script>alert('REMEDIATED_SAFE');</script>"
    comment_resp = client.post('/tickets/1/comment', data={'comment': xss_payload}, follow_redirects=True)
    assert comment_resp.status_code == 200
    # The raw unescaped script tag MUST NOT appear as executable HTML
    assert b"<script>alert('REMEDIATED_SAFE');</script>" not in comment_resp.data
    assert b"&lt;script&gt;" in comment_resp.data

def test_remediated_idor_access_denied(client):
    """Verify IDOR is blocked: unauthenticated or unauthorized users cannot access other tickets."""
    # 1. Unauthenticated access blocked
    resp_unauth = client.get('/api/v1/tickets/1')
    assert resp_unauth.status_code == 401

    # 2. Logged in as Carol (id=4), attempting to access Alice's ticket (id=1, author_id=2)
    client.post('/login', data={'username': 'carol', 'password': 'CarolQA#2026'}, follow_redirects=True)
    resp_forbidden = client.get('/api/v1/tickets/1')
    assert resp_forbidden.status_code == 403

def test_remediated_debug_endpoint_restricted(client):
    """Verify diagnostic endpoint is restricted from unauthenticated access."""
    resp = client.get('/api/v1/system/debug')
    assert resp.status_code == 403

def test_prometheus_metrics_endpoint(client):
    """Verify Prometheus metrics are exposed and track requests."""
    # Hit an endpoint
    client.get('/api/v1/health')
    resp = client.get('/metrics')
    assert resp.status_code == 200
    assert b"helpdesk_http_requests_total" in resp.data
