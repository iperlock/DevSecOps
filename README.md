# SecDesk - DevSecOps HelpDesk Platform
**Class:** ING-5-J-SSIRE-A - **Authors:** Chams Bach Chaouch, Oussema Bach Chaouch - **TEK-UP University** - 2025/2026
**Repository:** https://github.com/iperlock/DevSecOps

SecDesk is an IT helpdesk (tickets, comments, admin triage) built with a **real attack surface** and then secured
across the whole lifecycle: *write -> build -> test -> deliver -> deploy -> observe*.

| Version | What it is |
| :--- | :--- |
| git tag **`v1.0-vulnerable`** | the deliberately vulnerable baseline (VULN-01..05) - kept as before-remediation evidence |
| branch **`main`** | the remediated application, hardened container, blocking pipeline, Kubernetes deployment |

---

## Architecture

```
Developer -> GitHub repo -> GitHub Actions: tests (SQLite+PostgreSQL) -> Gitleaks -> Semgrep -> Trivy fs
          -> image build -> Trivy image -> test deployment -> DAST (probes + OWASP ZAP) -> manifest audit
          -> ghcr.io (only if every gate passed) -> Kubernetes (kind / minikube / Docker Desktop)

Kubernetes namespace helpdesk-prod (PodSecurity "restricted", default-deny NetworkPolicy)
  Service :5000 -> helpdesk-web x2 (gunicorn, UID 10001, read-only rootfs) --5432--> helpdesk-db (PostgreSQL 16, no egress)
  /metrics -> Prometheus -> alert rules -> Grafana          JSON security events -> stdout (kubectl logs / Loki)
```
Full diagram: [`DevSecOps_HelpDesk_Architecture_Diagram.pdf`](DevSecOps_HelpDesk_Architecture_Diagram.pdf).

## Requirements coverage

| Requirement (spec section) | Where | Verified by |
| :--- | :--- | :--- |
| Backend, DB, 2 roles, fictional sensitive data (3, 4.1) | `app/`, PostgreSQL / SQLite | `tests/` (39 tests) |
| Multi-stage, minimal, non-root image, no secrets/.git (4.1) | `Dockerfile`, allowlist `.dockerignore` | CI image hygiene step, `tests/test_container_security.py` |
| >= 4 vulnerabilities, 3+ categories, STRIDE (4.2) | `docs/vulnerability_catalog.md`, `docs/threat_model_stride.md` | tag `v1.0-vulnerable`, `docs/evidence/` |
| Blocking pipeline + written policy (4.3) | `.github/workflows/devsecops.yml`, `.gitlab-ci.yml`, `docs/security_blocking_policy.md` | `scripts/demo_inject.py` + red/green runs |
| Secret management + rotation order (4.4) | `scripts/generate_env.py`, `scripts/deploy_k8s.*`, `docs/secret_management_and_rotation.md` | Gitleaks 34 -> 0 findings |
| Hardened Kubernetes, default-deny, no plaintext secrets (4.5) | `k8s/` (+ Kyverno bonus) | `scripts/validate_k8s_manifests.py`, Trivy config, kind job |
| DAST: 2+ vulns confirmed, fixed, retested (4.6) | `dast/run_dast.py`, `dast/zap-baseline.conf` | 5 confirmed on the tag, 0 on main |
| Attack visible in telemetry + response plan (4.7) | `app/metrics.py`, `observability/`, `docs/incident_response_plan.md` | `docs/evidence/runtime_detection_main.txt` |

## Quick start

**Local (SQLite)**
```bash
python -m venv .venv && . .venv/bin/activate        # Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python scripts/generate_env.py                       # writes a git-ignored .env with random secrets
python run.py                                        # http://localhost:5000
python -m pytest -q
```

**Docker Compose (app + PostgreSQL, optional monitoring)**
```bash
python scripts/generate_env.py
docker compose up -d --build                         # http://localhost:5000
docker compose --profile monitoring up -d            # + Prometheus :9090, Grafana :3000
```

**Kubernetes (Docker Desktop / minikube / kind)**
```bash
./scripts/deploy_k8s.sh                              # Windows: .\scripts\deploy_k8s.ps1
kubectl port-forward svc/helpdesk-web-service 5000:5000 -n helpdesk-prod
```
The deploy script builds the image, creates the Secret with fresh random values (never stored in git),
applies the manifests and waits for the rollout. `--rotate` / `-Rotate` rotates the application secrets.

## Security checks you can run locally

```bash
python scripts/run_security_pipeline.py              # real Gitleaks, Semgrep, Trivy (+ tests, k8s audit)
python scripts/demo_inject.py secret plant           # prepared fictional leak -> pipeline BLOCKED
python scripts/demo_inject.py secret remove          # fixed -> pipeline PASSED
python dast/run_dast.py --target http://localhost:5000
python scripts/validate_k8s_manifests.py
```
Scanners are used from PATH, or through their official Docker images when not installed.

## Fictional demo accounts

Seeded test users of a lab application (not secrets of any real system):

| Role | Username | Password |
| :--- | :--- | :--- |
| Admin | `admin` | `AdminPass2026!` |
| User | `alice` | `AliceSecure#1` |
| User | `bob` | `BobSupport$2` |
| User | `carol` | `CarolQA#2026` |

## Documentation

- Security report (PDF): [`SecDesk_DevSecOps_Security_Report.pdf`](SecDesk_DevSecOps_Security_Report.pdf)
- Live demo script: [`docs/final_demonstration_guide.md`](docs/final_demonstration_guide.md) - slides outline: [`docs/presentation_slides.md`](docs/presentation_slides.md)
- Vulnerabilities before/after: [`docs/vulnerability_catalog.md`](docs/vulnerability_catalog.md) - raw tool output: [`docs/evidence/`](docs/evidence/)
- Threat model: [`docs/threat_model_stride.md`](docs/threat_model_stride.md) - blocking policy: [`docs/security_blocking_policy.md`](docs/security_blocking_policy.md)
- Secrets & rotation: [`docs/secret_management_and_rotation.md`](docs/secret_management_and_rotation.md) - incident response: [`docs/incident_response_plan.md`](docs/incident_response_plan.md)

## Repository layout

```
app/                 Flask app (routes, templates, static/js, database layer, metrics)
dast/                DAST probes + OWASP ZAP baseline rules
k8s/                 namespace, configmap, PostgreSQL, app, service, NetworkPolicies, Kyverno; Secret example (no values)
observability/       Prometheus config + alert rules, Grafana provisioning + dashboard, Loki/Promtail configs
scripts/             deploy_k8s.(sh|ps1), generate_env.py, run_security_pipeline.py, demo_inject.py, validate_k8s_manifests.py
tests/               unit, security-regression, container, DAST-over-HTTP and PostgreSQL tests
docs/                report sources, runbooks, evidence
.github/workflows/   GitHub Actions pipeline (actions pinned by commit SHA)
.gitlab-ci.yml       equivalent GitLab CI pipeline
.gitleaks.toml / .gitleaksignore / .semgrep.yml / trivy.yaml / .pre-commit-config.yaml
```

## Limitations

A green pipeline does not mean the application is secure. Known residual risks: no anti-CSRF tokens (SameSite=Lax
cookies mitigate), no login rate limiting (failed logins are detected and alerted), `/metrics` is unauthenticated inside
the cluster, no TLS on the local cluster, and the old fictional secrets remain in git history (rotated, not purged).
See the security report, section 12.

*AI use: the team designed and built SecDesk, its pipelines, deployment and documentation across milestones 1-7.
For the final review, an AI assistant (Anthropic Claude) was used to audit the repository and to help implement and
document the resulting fixes. The team reviewed every change and verified the results by re-running the tests,
scanners and DAST.*
