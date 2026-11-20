import os
import tempfile

import pytest

from app import create_app
from app.config import Config


def make_config(**overrides):
    """Isolated test configuration: fresh SQLite file, random session key."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    attrs = {"TESTING": True, "DEBUG": False, "DATABASE_URL": None,
             "DATABASE_PATH": path, "SECRET_KEY": None}
    attrs.update(overrides)
    return type("IsolatedTestConfig", (Config,), attrs), path


@pytest.fixture
def app():
    cfg, path = make_config()
    application = create_app(cfg)
    yield application
    if os.path.exists(path):
        os.unlink(path)


@pytest.fixture
def client(app):
    with app.test_client() as c:
        yield c


def login(client, username, password):
    return client.post("/login", data={"username": username, "password": password}, follow_redirects=True)
