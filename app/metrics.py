import time
import json
import logging
from flask import request, Response, g
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

# Metrics definitions
HTTP_REQUESTS_TOTAL = Counter(
    'helpdesk_http_requests_total',
    'Total count of HTTP requests processed by SecDesk HelpDesk',
    ['method', 'endpoint', 'status_code']
)

HTTP_REQUEST_DURATION_SECONDS = Histogram(
    'helpdesk_http_request_duration_seconds',
    'HTTP request latencies in seconds',
    ['endpoint']
)

SECURITY_ATTACKS_TOTAL = Counter(
    'helpdesk_security_attacks_total',
    'Detected security attack attempts and offensive payloads',
    ['attack_type', 'endpoint']
)

AUTH_FAILURES_TOTAL = Counter(
    'helpdesk_auth_failures_total',
    'Failed login attempts (brute-force / credential-stuffing signal)'
)

# Form fields whose values must never be logged, even as a payload sample
SENSITIVE_FIELDS = {"password", "password_confirm", "secret", "token", "api_key"}

# Structured JSON Logger for Security Events
security_logger = logging.getLogger("secops.audit")
security_logger.setLevel(logging.INFO)
if not security_logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter('%(message)s')
    handler.setFormatter(formatter)
    security_logger.addHandler(handler)

def record_security_event(attack_type, details=None):
    """Log structured security incident and increment Prometheus metric."""
    endpoint = request.path if request else "unknown"
    client_ip = request.remote_addr if request else "127.0.0.1"

    SECURITY_ATTACKS_TOTAL.labels(attack_type=attack_type, endpoint=endpoint).inc()

    event_payload = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "event": "SECURITY_ATTACK_DETECTED",
        "attack_type": attack_type,
        "endpoint": endpoint,
        "method": request.method if request else "UNKNOWN",
        "client_ip": client_ip,
        "user_agent": request.headers.get("User-Agent", "Unknown") if request else "Unknown",
        "details": details or {}
    }
    security_logger.info(json.dumps(event_payload))

def record_auth_failure(username):
    """Count a failed login and emit a structured event (never the password)."""
    AUTH_FAILURES_TOTAL.inc()
    security_logger.info(json.dumps({
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "event": "AUTH_FAILURE",
        "username": username,
        "client_ip": request.remote_addr,
        "endpoint": request.path,
    }))


def check_offensive_patterns(req):
    """Inspect incoming HTTP requests for simulated attack patterns."""
    url = req.url.lower()
    raw_query = req.query_string.decode('utf-8', errors='ignore').lower()

    # Detect SQL Injection signatures
    sqli_keywords = ["union", "select", "--", "or 1=1", "drop table", "benchmark(", "sleep("]
    if any(k in raw_query for k in sqli_keywords) or any(k in url for k in sqli_keywords):
        record_security_event(
            attack_type="SQL_INJECTION_ATTEMPT",
            details={"raw_query": req.query_string.decode('utf-8', errors='ignore')[:120]}
        )
        return

    # Detect Stored / Reflected XSS signatures
    xss_keywords = ["<script", "javascript:", "onerror=", "onload=", "<img", "alert("]
    if any(k in raw_query for k in xss_keywords):
        record_security_event(
            attack_type="XSS_PROBE_ATTEMPT",
            details={"raw_query": req.query_string.decode('utf-8', errors='ignore')[:120]}
        )
        return

    # Check POST form data
    if req.method == 'POST':
        for key, val in req.form.items():
            if key.lower() in SENSITIVE_FIELDS:
                continue
            val_lower = str(val).lower()
            if any(k in val_lower for k in xss_keywords):
                record_security_event(
                    attack_type="STORED_XSS_PAYLOAD",
                    details={"field": key, "sample": str(val)[:80]}
                )
                return

    # Detect Unauthorized Reconnaissance / Debug Endpoint Probing
    if "/system/debug" in req.path:
        record_security_event(
            attack_type="RECONNAISSANCE_DEBUG_PROBE",
            details={"path": req.path}
        )

def init_metrics(app):
    """Register Prometheus metrics hooks and route."""
    @app.before_request
    def before_request_hook():
        g.start_time = time.time()
        # Telemetry signature detection
        if not request.path.startswith('/static') and request.path != '/metrics':
            check_offensive_patterns(request)

    @app.after_request
    def after_request_hook(response):
        if request.path != '/metrics' and not request.path.startswith('/static'):
            duration = time.time() - getattr(g, 'start_time', time.time())
            endpoint = request.endpoint or request.path
            HTTP_REQUESTS_TOTAL.labels(
                method=request.method,
                endpoint=endpoint,
                status_code=response.status_code
            ).inc()
            HTTP_REQUEST_DURATION_SECONDS.labels(endpoint=endpoint).observe(duration)
        return response

    @app.route('/metrics')
    def metrics_endpoint():
        """Expose standard Prometheus metrics."""
        return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)
