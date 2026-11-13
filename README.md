# SecDesk - Enterprise DevSecOps HelpDesk Platform
**Class:** ING-5-J-SSIRE-A &bull; **Authors:** Chams Bach Chaouch &bull; Oussema Bach Chaouch &bull; **Institution:** TEK-UP UNIVERSITY &bull; **Academic Year:** 2025/2026  
**Repository:** [https://github.com/iperlock/DevSecOps](https://github.com/iperlock/DevSecOps)  
**Deliverable Status:** ALL MILESTONES (1 THROUGH FINAL) COMPLETED & VERIFIED

---

## 1. Project Overview & Architecture

**SecDesk** is an enterprise IT HelpDesk and incident triage web platform designed and hardened under strict DevSecOps governance following the complete lifecycle:  
$$\text{Write} \longrightarrow \text{Build} \longrightarrow \text{Test} \longrightarrow \text{Deliver} \longrightarrow \text{Deploy} \longrightarrow \text{Observe}$$

### Core Platform Capabilities
- **Multi-tier Role-Based Access Control (RBAC):** Granular separation between standard `End-User` (Alice, Bob, Carol) and `Admin` IT supervisors.
- **Relational Storage:** Dual-engine support for SQLite (local dev) and PostgreSQL 16 (container / Kubernetes orchestration).
- **Deliberate Security Surface:** 5 intentional, documented security flaws across 4 OWASP Top 10 categories to prove automated pipeline blocking and DAST detection.
- **Multi-Stage Container Hardening:** Minimal Alpine base image executing as unprivileged user `appuser:secops` (`UID 10001`, `GID 10001`).
- **Automated CI/CD Pipeline:** GitLab CI (`.gitlab-ci.yml`) and GitHub Actions (`devsecops.yml`) enforcing hard blocking security gates (Gitleaks, Semgrep SAST, Trivy SCA, Trivy Image).
- **Zero-Trust Kubernetes Deployment:** Isolated namespace `helpdesk-prod`, restrictive `securityContext` (`readOnlyRootFilesystem: true`, `capabilities.drop: ["ALL"]`), and default-deny `NetworkPolicy`.
- **Runtime Observability & Telemetry:** Prometheus (`/metrics`), Grafana Loki structured JSON logs, and a 5-phase Incident Response Runbook (*Detect &rarr; Contain &rarr; Eradicate &rarr; Restore &rarr; Learn*).

---

## 2. Milestone Progress & Verification Matrix

| Milestone | Expected Result (Specifications Section 6) | Status | Verification Evidence / Command |
| :--- | :--- | :---: | :--- |
| **1 - Theme** | Team, approved theme, initial reference architecture | **PASSED** | Completed Appendix A & [Architecture Diagram](DevSecOps_HelpDesk_Architecture_Diagram.pdf) |
| **2 - Application** | Working application and Git repository | **PASSED** | Fully functional Flask app, RBAC, fictional data & 11 pytest cases |
| **3 - Container** | Multi-stage Dockerfile and Docker Compose | **PASSED** | `Dockerfile` (Alpine, non-root UID 10001) & `docker-compose.yml` |
| **4 - CI/CD** | Build, tests, and first security check (Secrets/SAST) | **PASSED** | Pipeline configured with Gitleaks and Semgrep; blocking policy documented |
| **5 - Security** | SAST, secrets, dependencies, and image scanning | **PASSED** | Semgrep, Gitleaks, Trivy FS, and Trivy Image; `scripts/run_security_pipeline.py` |
| **6 - Kubernetes** | Deployment, securityContext, and NetworkPolicy | **PASSED** | `k8s/` manifests (non-root, read-only rootfs, default-deny netpol, Kyverno) |
| **7 - DAST & Logs** | Two dynamic tests and one runtime detection | **PASSED** | `dast/run_dast.py` confirms SQLi/XSS before and safe after; Prometheus `/metrics` |
| **Final** | Security Report, repo, slides, and demonstration | **PASSED** | 8-Page PDF Report, Slide Deck Outline, and 8-Step Demo Guide |

---

## 3. Pre-Seeded Fictional Credentials

The application initializes with realistic enterprise support incidents and credentials:

| Role | Username | Email | Password | Department | Permissions |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Admin** | `admin` | `admin@tekup.tn` | `AdminPass2026!` | Cybersecurity & IT Ops | Global triage queue, status transitions, audit log inspection, user roster. |
| **User** | `alice` | `alice.smith@tekup.tn` | `AliceSecure#1` | Software Engineering | Standard ticket submission and personal ticket browsing. |
| **User** | `bob` | `bob.martin@tekup.tn` | `BobSupport$2` | DevOps & Cloud | Infrastructure ticket submission. |
| **User** | `carol` | `carol.dev@tekup.tn` | `CarolQA#2026` | Quality Assurance | QA support requests. |

---

## 4. Quick Start & Execution

### Local Development
```bash
# 1. Clone repository
git clone https://github.com/iperlock/DevSecOps.git
cd DevSecOps

# 2. Install dependencies
pip install -r requirements.txt

# 3. Launch application server
python run.py
# Access Web UI at http://localhost:5000
```

### Docker Compose (Hardened Multi-Container Stack)
```bash
# Build and run application and PostgreSQL database
docker compose up --build -d

# Verify container health and non-root execution
docker compose ps
curl http://localhost:5000/api/v1/health
```

### Automated Test Suite Execution (21 Tests, 100% Pass)
```bash
python -m pytest -v
```

---

## 5. Security Pipeline & Demonstration Commands

### 1. Demonstrate Pipeline Blocking on Secret Leak
```bash
python scripts/run_security_pipeline.py --simulate-leak
# Result: Gitleaks halts pipeline with Exit Code 1 (Masks secret value)
```

### 2. Demonstrate Pipeline Passing in Remediated State
```bash
python scripts/run_security_pipeline.py --remediated
# Result: All 5 security gates pass with Exit Code 0
```

### 3. Demonstrate DAST Dynamic Confirmation (Before vs After Remediation)
```bash
python -m pytest tests/test_dast_suite.py -v
# Confirms SQLi, XSS, IDOR before remediation; verifies zero vulnerabilities after.
```

### 4. Audit Kubernetes Manifests
```bash
python scripts/validate_k8s_manifests.py
# Validates securityContext, NetworkPolicy default-deny, and secret decoupling.
```

### 5. Check Prometheus Telemetry & Intrusion Metrics
```bash
curl -s http://localhost:5000/metrics | grep helpdesk_security_attacks
```

---

## 6. Project Deliverables Index

- 📄 **Final Security Report (8 Pages, PDF):** [`SecDesk_DevSecOps_Security_Report.pdf`](SecDesk_DevSecOps_Security_Report.pdf)
- 📄 **Architecture Diagram (PDF):** [`DevSecOps_HelpDesk_Architecture_Diagram.pdf`](DevSecOps_HelpDesk_Architecture_Diagram.pdf)
- 📘 **Mandatory Final Demonstration Guide (8-10 min):** [`docs/final_demonstration_guide.md`](docs/final_demonstration_guide.md)
- 📊 **Presentation Slides Outline:** [`docs/presentation_slides.md`](docs/presentation_slides.md)
- 🛡️ **STRIDE Threat Model:** [`docs/threat_model_stride.md`](docs/threat_model_stride.md)
- 🔍 **Pre-Remediation Vulnerability Dossier:** [`docs/vulnerability_catalog.md`](docs/vulnerability_catalog.md)
- 🛑 **CI/CD Security Blocking Policy:** [`docs/security_blocking_policy.md`](docs/security_blocking_policy.md)
- 🔑 **Secret Management & 3-Step Rotation Runbook:** [`docs/secret_management_and_rotation.md`](docs/secret_management_and_rotation.md)
- 🚨 **Incident Response Plan & Runbook:** [`docs/incident_response_plan.md`](docs/incident_response_plan.md)
- ☸️ **Kubernetes Manifests:** [`k8s/`](k8s/) (Namespace, Deployment, Service, ConfigMap, Secrets, NetworkPolicy, Kyverno)
- 🔄 **Pipelines:** [`.github/workflows/devsecops.yml`](.github/workflows/devsecops.yml) and [`.gitlab-ci.yml`](.gitlab-ci.yml)
- 🎯 **Automated DAST Scanner:** [`dast/run_dast.py`](dast/run_dast.py) and [`dast/zap-baseline.conf`](dast/zap-baseline.conf)

---

## 7. Repository File Tree

```
DevSecOps/
├── .github/workflows/devsecops.yml # GitHub Actions Automated Pipeline
├── .gitlab-ci.yml                  # GitLab CI Automated Pipeline (Recommended Tool)
├── .gitleaks.toml                  # Gitleaks Secret Scanning Configuration & Rules
├── .semgrep.yml                    # Semgrep SAST Custom OWASP Top 10 Rules
├── trivy.yaml                      # Trivy Dependency & Image Scanner Configuration
├── Dockerfile                      # Hardened Multi-Stage Dockerfile (Alpine, Non-root UID 10001)
├── docker-compose.yml              # Multi-tier stack (App + PostgreSQL) with securityContext
├── .dockerignore                   # Build exclusion rules preventing artifact leakage
├── .gitignore                      # Git repository exclusion rules
├── .env.example                    # Environment variable template with fictional mocks
├── pytest.ini                      # Pytest runner configuration
├── requirements.txt                # Pinned production and test dependencies
├── run.py                          # WSGI application entry point
├── README.md                       # Comprehensive platform documentation
│
├── app/                            # Application Source Code
│   ├── __init__.py                 # Flask factory, context processors & DB init
│   ├── config.py                   # App configuration & remediation toggle
│   ├── database.py                 # Relational database schema & connection handlers
│   ├── seed_data.py                # Fictional users, tickets & audit seed data
│   ├── metrics.py                  # Prometheus metrics (/metrics) & structured JSON logging
│   ├── routes/
│   │   ├── auth.py                 # Authentication, registration & RBAC guards
│   │   ├── tickets.py              # Ticket management, comments & admin triage
│   │   └── api.py                  # REST API & deliberate vulnerability endpoints
│   ├── static/css/style.css        # Responsive custom stylesheet
│   └── templates/                  # Jinja2 HTML Templates
│       ├── base.html               # Master layout
│       ├── index.html              # Landing page
│       ├── login.html              # Sign in portal
│       ├── register.html           # User registration
│       ├── dashboard.html          # Ticket metrics & search
│       ├── create_ticket.html      # Ticket submission form
│       ├── ticket_detail.html      # Details & comment thread
│       └── admin.html              # Global triage & audit log
│
├── dast/                           # Dynamic Application Security Testing
│   ├── run_dast.py                 # Automated Python DAST exploitation engine
│   └── zap-baseline.conf           # OWASP ZAP baseline scan configuration
│
├── docs/                           # Formal Technical Documentation
│   ├── final_demonstration_guide.md # Minute-by-minute 8-10 min demonstration guide
│   ├── presentation_slides.md      # Presentation slides structure and speaker notes
│   ├── threat_model_stride.md      # STRIDE threat model & OWASP Top 10 mapping
│   ├── vulnerability_catalog.md    # Pre-remediation flaw catalog & PoCs
│   ├── security_blocking_policy.md # Written and justified CI/CD blocking policy
│   ├── secret_management_and_rotation.md # 3-step emergency rotation runbook
│   └── incident_response_plan.md   # 5-phase Incident Response Runbook
│
├── k8s/                            # Kubernetes Hardened Manifests
│   ├── 00-namespace.yaml           # Restricted PodSecurity namespace
│   ├── 01-secret.yaml              # Decoupled Kubernetes Secret
│   ├── 02-configmap.yaml           # Application ConfigMap
│   ├── 03-postgres-pvc.yaml        # PersistentVolumeClaim for PostgreSQL
│   ├── 04-postgres-deployment.yaml # Hardened PostgreSQL Deployment & Service
│   ├── 05-app-deployment.yaml      # Hardened App Deployment (read-only rootfs, UID 10001)
│   ├── 06-app-service.yaml         # ClusterIP / NodePort Service
│   ├── 07-network-policy.yaml      # Zero-trust default-deny NetworkPolicies
│   └── 08-kyverno-admission-policy.yaml # Kyverno Admission Control ClusterPolicy (Bonus)
│
├── observability/                  # Telemetry & Monitoring Stack
│   ├── prometheus.yml              # Prometheus scrape configuration
│   ├── alert_rules.yml             # Intrusion & anomaly alert rules
│   ├── loki-config.yaml            # Grafana Loki log ingestion config
│   ├── promtail-config.yaml        # Promtail log pipeline config
│   └── grafana_dashboard.json      # Pre-built Grafana telemetry dashboard
│
├── scripts/                        # Automation & Verification Scripts
│   ├── run_security_pipeline.py    # Local multi-stage pipeline verification engine
│   ├── validate_k8s_manifests.py   # Kubernetes manifest compliance auditor
│   ├── deploy_k8s.sh               # Bash deployment script for Minikube / kind
│   └── deploy_k8s.ps1              # PowerShell deployment script for Windows
│
└── tests/                          # Automated Pytest Suite (21 Tests Passing)
    ├── test_auth.py                # Authentication & RBAC enforcement tests
    ├── test_tickets.py             # Ticket management workflow tests
    ├── test_vulnerabilities.py     # PoC exploitation tests for deliberate flaws
    ├── test_container_security.py  # Dockerfile & Docker Compose security checks
    ├── test_remediation.py         # Post-remediation verification tests
    └── test_dast_suite.py          # Dynamic confirmation tests before & after fix
```
