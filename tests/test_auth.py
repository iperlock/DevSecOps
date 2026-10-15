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

def test_login_success(client):
    """Verify admin login with valid seeded credentials."""
    response = client.post('/login', data={
        'username': 'admin',
        'password': 'AdminPass2026!'
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"Welcome back, admin" in response.data

def test_login_invalid_password(client):
    """Verify login rejection with incorrect password."""
    response = client.post('/login', data={
        'username': 'admin',
        'password': 'WrongPassword123'
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"Invalid credentials" in response.data

def test_user_registration(client):
    """Verify new user registration and subsequent login."""
    reg_response = client.post('/register', data={
        'username': 'newengineer',
        'email': 'engineer@tekup.tn',
        'password': 'SecurePassword#2026',
        'department': 'Software Engineering'
    }, follow_redirects=True)
    assert reg_response.status_code == 200
    assert b"Registration successful" in reg_response.data

    login_response = client.post('/login', data={
        'username': 'newengineer',
        'password': 'SecurePassword#2026'
    }, follow_redirects=True)
    assert login_response.status_code == 200
    assert b"Welcome back, newengineer" in login_response.data

def test_admin_route_protection_for_regular_user(client):
    """Verify standard users cannot access /admin route."""
    # Login as regular user
    client.post('/login', data={
        'username': 'alice',
        'password': 'AliceSecure#1'
    }, follow_redirects=True)

    # Attempt to access admin panel
    response = client.get('/admin', follow_redirects=True)
    assert response.status_code == 200
    assert b"Access denied: Administrative privileges required" in response.data
