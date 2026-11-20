"""Runs the real DAST probes (dast/run_dast.py) over HTTP against a live,
locally started instance of the remediated application.

The 'before' half of the before/after evidence is produced by running the same
scanner against git tag v1.0-vulnerable (see docs/final_demonstration_guide.md).
"""
import os
import socket
import threading
import time

import pytest
from werkzeug.serving import make_server

from app import create_app
from dast.run_dast import (probe_debug_misconfiguration, probe_idor_access_control,
                           probe_security_headers, probe_sql_injection, probe_stored_xss)
from tests.conftest import make_config


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def live_server():
    cfg, path = make_config()
    app = create_app(cfg)
    port = _free_port()
    server = make_server("127.0.0.1", port, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    time.sleep(0.5)
    yield f"http://127.0.0.1:{port}"
    server.shutdown()
    if os.path.exists(path):
        os.unlink(path)


@pytest.mark.parametrize("probe", [probe_sql_injection, probe_stored_xss, probe_idor_access_control,
                                   probe_debug_misconfiguration, probe_security_headers],
                         ids=["VULN-01-sqli", "VULN-02-xss", "VULN-03-idor", "VULN-04-debug", "headers"])
def test_dast_probe_finds_nothing_after_remediation(live_server, probe):
    safe, result = probe(live_server)
    assert safe is True, result
    assert result["status"] == "REMEDIATED_SAFE"
