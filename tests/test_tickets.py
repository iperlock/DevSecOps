import pytest
from app import create_app
from app.config import Config
import tempfile
import os

class TestConfig(Config):
    TESTING = True
    DEBUG = False

@pytest.fixture
def client():
    db_fd, db_path = tempfile.mkstemp()
    TestConfig.DATABASE_PATH = db_path
    app = create_app(TestConfig)

    with app.test_client() as client:
        yield client

    os.close(db_fd)
    if os.path.exists(db_path):
        os.unlink(db_path)

def test_dashboard_requires_login(client):
    """Verify unauthenticated requests redirect to login."""
    response = client.get('/dashboard', follow_redirects=False)
    assert response.status_code == 302
    assert '/login' in response.headers['Location']

def test_ticket_creation_and_view(client):
    """Verify logged-in user can submit a ticket and view its details."""
    client.post('/login', data={'username': 'alice', 'password': 'AliceSecure#1'}, follow_redirects=True)

    create_resp = client.post('/tickets/new', data={
        'title': 'Test Jenkins Agent Disconnection',
        'category': 'Cloud Infrastructure',
        'priority': 'High',
        'description': 'Jenkins agent node-4 dropped connection during build stage.'
    }, follow_redirects=True)
    assert create_resp.status_code == 200
    assert b"Test Jenkins Agent Disconnection" in create_resp.data

def test_admin_can_update_status(client):
    """Verify admin can change status of a ticket."""
    client.post('/login', data={'username': 'admin', 'password': 'AdminPass2026!'}, follow_redirects=True)

    status_resp = client.post('/tickets/1/status', data={'status': 'Resolved'}, follow_redirects=True)
    assert status_resp.status_code == 200
    assert b"status updated to Resolved" in status_resp.data
