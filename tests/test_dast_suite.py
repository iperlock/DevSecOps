import pytest
import threading
import time
import requests
from app import create_app
from app.config import Config
import tempfile
import os
from dast.run_dast import probe_sql_injection, probe_stored_xss, probe_idor_access_control, probe_debug_misconfiguration

class LiveTestConfig(Config):
    TESTING = True
    DEBUG = False
    PORT = 5055

@pytest.fixture(scope="module")
def vulnerable_server():
    db_fd, db_path = tempfile.mkstemp()
    LiveTestConfig.DATABASE_PATH = db_path
    LiveTestConfig.SECURITY_PATCH_ENABLED = False
    app = create_app(LiveTestConfig)

    server = threading.Thread(
        target=lambda: app.run(host="127.0.0.1", port=5055, debug=False, use_reloader=False),
        daemon=True
    )
    server.start()
    time.sleep(1.5)

    yield "http://127.0.0.1:5055"

    os.close(db_fd)
    if os.path.exists(db_path):
        os.unlink(db_path)

def test_dast_confirms_vulnerabilities_before_remediation(vulnerable_server):
    """
    Compliance: Section 4.6
    'Dynamically confirm at least two vulnerabilities, fix them and rerun the tests.'
    Verifies that DAST confirms SQLi and Stored XSS before remediation.
    """
    # 1. SQL Injection is confirmed vulnerable
    sqli_safe, sqli_res = probe_sql_injection(vulnerable_server)
    assert sqli_safe is False
    assert sqli_res["status"] == "CONFIRMED_VULNERABLE"

    # 2. Stored XSS is confirmed vulnerable
    xss_safe, xss_res = probe_stored_xss(vulnerable_server)
    assert xss_safe is False
    assert xss_res["status"] == "CONFIRMED_VULNERABLE"

    # 3. IDOR is confirmed vulnerable
    idor_safe, idor_res = probe_idor_access_control(vulnerable_server)
    assert idor_safe is False
    assert idor_res["status"] == "CONFIRMED_VULNERABLE"

    # 4. Debug misconfiguration is confirmed vulnerable
    debug_safe, debug_res = probe_debug_misconfiguration(vulnerable_server)
    assert debug_safe is False
    assert debug_res["status"] == "CONFIRMED_VULNERABLE"

@pytest.fixture(scope="module")
def remediated_server():
    db_fd, db_path = tempfile.mkstemp()
    RemediatedConfig = type("RemediatedConfig", (Config,), {
        "TESTING": True,
        "DEBUG": False,
        "PORT": 5056,
        "DATABASE_PATH": db_path,
        "SECURITY_PATCH_ENABLED": True,
        "SECRET_KEY": "remediated-secret-token-key-2026",
        "INTERNAL_API_KEY": ""
    })
    app = create_app(RemediatedConfig)

    server = threading.Thread(
        target=lambda: app.run(host="127.0.0.1", port=5056, debug=False, use_reloader=False),
        daemon=True
    )
    server.start()
    time.sleep(1.5)

    yield "http://127.0.0.1:5056"

    os.close(db_fd)
    if os.path.exists(db_path):
        os.unlink(db_path)

def test_dast_confirms_all_clean_after_remediation(remediated_server):
    """
    Compliance: Section 4.6 & 10
    'The two vulnerabilities are observed before remediation and are no longer confirmed afterward.'
    """
    # 1. SQL Injection is neutralized
    sqli_safe, sqli_res = probe_sql_injection(remediated_server)
    assert sqli_safe is True
    assert sqli_res["status"] == "REMEDIATED_SAFE"

    # 2. Stored XSS is neutralized
    xss_safe, xss_res = probe_stored_xss(remediated_server)
    assert xss_safe is True
    assert xss_res["status"] == "REMEDIATED_SAFE"

    # 3. IDOR is neutralized
    idor_safe, idor_res = probe_idor_access_control(remediated_server)
    assert idor_safe is True
    assert idor_res["status"] == "REMEDIATED_SAFE"

    # 4. Debug misconfiguration is neutralized
    debug_safe, debug_res = probe_debug_misconfiguration(remediated_server)
    assert debug_safe is True
    assert debug_res["status"] == "REMEDIATED_SAFE"
