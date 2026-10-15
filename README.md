# SecDesk - Enterprise HelpDesk Ticketing Platform
**Course:** ING-5-SSIR DevSecOps | **Institution:** TEK-UP University  
**Project:** Secure Containerized Application Lifecycle  
**Milestone:** 2 (Working Application & Git Repository)

---

## 1. Overview

SecDesk is a secure, role-based IT HelpDesk and Incident Tracking web application built using Python (Flask), a relational database engine (SQLite for local development, PostgreSQL compatible for orchestration), and responsive frontend components. 

The application is engineered specifically for the TEK-UP DevSecOps curriculum, featuring:
- Multi-tier Role-Based Access Control (**User** and **Admin**).
- Realistic seeded fictional enterprise data (IT incidents, server IPs, mock credentials, and audit logs).
- Deliberate, documented security flaws spanning multiple OWASP Top 10 categories to support automated pipeline blocking (Milestones 4-5) and runtime dynamic scanning (Milestone 7).

---

## 2. Pre-Seeded Fictional Credentials

The database is automatically initialized and seeded on first run:

| Role | Username | Email | Password | Department | Permissions |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Admin** | `admin` | `admin@tekup.tn` | `AdminPass2026!` | Cybersecurity & IT Ops | Full ticket triage, status management, audit log inspection, user roster. |
| **User** | `alice` | `alice.smith@tekup.tn` | `AliceSecure#1` | Software Engineering | Submit tickets, browse own tickets, participate in comment threads. |
| **User** | `bob` | `bob.martin@tekup.tn` | `BobSupport$2` | DevOps & Cloud | Infrastructure incident submission and tracking. |
| **User** | `carol` | `carol.dev@tekup.tn` | `CarolQA#2026` | Quality Assurance | QA support requests. |

---

## 3. Deliberate Security Surface (Pre-Remediation)

SecDesk incorporates intentional security flaws documented in [`docs/vulnerability_catalog.md`](docs/vulnerability_catalog.md) and mapped to STRIDE in [`docs/threat_model_stride.md`](docs/threat_model_stride.md):

1. **VULN-01: SQL Injection (OWASP A03:2021 - Injection)**
   * Endpoint: `GET /api/v1/tickets/search?q=<query>`
   * Flaw: Direct string interpolation into SQLite/Postgres queries.
2. **VULN-02: Stored Cross-Site Scripting (OWASP A03:2021 - Injection / Stored Script)**
   * Endpoint: `POST /tickets/<id>/comment` rendered in `ticket_detail.html`
   * Flaw: Unescaped Jinja2 `| safe` filter allowing script injection into admin sessions.
3. **VULN-03: Insecure Direct Object Reference (OWASP A01:2021 - Broken Access Control)**
   * Endpoint: `GET /api/v1/tickets/<id>`
   * Flaw: Lack of object-level authorization checks.
4. **VULN-04: Security Misconfiguration & Diagnostic Leak (OWASP A05:2021)**
   * Endpoint: `GET /api/v1/system/debug`
   * Flaw: Publicly accessible server environment and runtime variables.
5. **VULN-05: Exposed Hardcoded Fallback Secrets (OWASP A07:2021)**
   * File: `app/config.py`
   * Flaw: Intentionally present fallback secrets for Gitleaks detection during CI/CD.

---

## 4. Quick Start & Local Execution

### Prerequisites
- Python 3.10+
- `pip` package manager

### Installation
```bash
# 1. Clone repository
git clone <repository-url>
cd DevSecOps

# 2. Install dependencies
pip install -r requirements.txt

# 3. Launch application
python run.py
```
Open **`http://localhost:5000`** in your browser.

---

## 5. Automated Verification & Testing

Run the test suite using `pytest`:
```bash
# Run unit & vulnerability tests
python -m pytest -v
```

All 11 tests validate core functionality and demonstrate vulnerability reproducibility:
- `tests/test_auth.py`: Authentication, registration, and RBAC enforcement.
- `tests/test_tickets.py`: Ticket creation, dashboard filtering, and admin actions.
- `tests/test_vulnerabilities.py`: Automated PoC validation of the 4 deliberate security flaws.

---

## 6. Project Structure

```
DevSecOps/
├── .gitignore                      # Git exclusion rules
├── pytest.ini                      # Pytest execution settings
├── requirements.txt                # Python dependencies
├── run.py                          # Application entry point
├── README.md                       # Repository guide
├── app/
│   ├── __init__.py                 # Flask factory & DB initialization
│   ├── config.py                   # Configuration & deliberate fallback secrets
│   ├── database.py                 # SQLite/PostgreSQL schema & connection handlers
│   ├── seed_data.py                # Fictional users, tickets & audit seed script
│   ├── routes/
│   │   ├── auth.py                 # Login, registration, RBAC decorators
│   │   ├── tickets.py              # Dashboard, ticket detail, comments
│   │   └── api.py                  # REST API & deliberate vulnerability endpoints
│   ├── static/
│   │   └── css/style.css           # Modern custom stylesheet
│   └── templates/
│       ├── base.html               # Base layout with navbar
│       ├── index.html              # Landing page & demo accounts
│       ├── login.html              # Login portal
│       ├── register.html           # User registration
│       ├── dashboard.html          # Ticket metrics & search
│       ├── create_ticket.html      # Support request form
│       ├── ticket_detail.html      # Details & comment thread (Stored XSS)
│       └── admin.html              # Global triage & security audit logs
├── docs/
│   ├── threat_model_stride.md      # STRIDE threat model & OWASP Top 10 mapping
│   └── vulnerability_catalog.md    # Pre-remediation flaw catalog & PoCs
└── tests/
    ├── test_auth.py                # Authentication & RBAC tests
    ├── test_tickets.py             # Ticket management workflow tests
    └── test_vulnerabilities.py     # Automated PoC test suite for VULN-01 to VULN-04
```
