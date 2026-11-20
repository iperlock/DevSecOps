# CI/CD Security Blocking Policy
**Institution:** TEK-UP University - ING-5-SSIR DevSecOps
**Project:** SecDesk HelpDesk Platform
**Compliance reference:** Section 4.3 (a pipeline that genuinely blocks, with a written and justified policy)

---

## 1. Objective

A pipeline that only *warns* lets known-critical issues reach production. Every gate below terminates the
pipeline with exit code `1`; no image is published and no deployment happens. The same tools and thresholds
run in GitHub Actions (`.github/workflows/devsecops.yml`), GitLab CI (`.gitlab-ci.yml`) and locally
(`python scripts/run_security_pipeline.py`).

```
tests -> secrets -> SAST -> dependencies -> image build -> image scan -> test deployment -> DAST -> (publish)
 any      any       ERROR    HIGH/CRIT                     HIGH/CRIT                       confirmed exploit /
 fail    finding                                                                           ZAP FAIL rule
```

## 2. Gates and thresholds

| Stage | Tool | Blocks when | Justification |
| :--- | :--- | :--- | :--- |
| 1. Tests | `pytest` (SQLite + PostgreSQL service) | any failing test | Functional and security-regression tests (one per vulnerability) must pass before scanning. |
| 2. Secrets | Gitleaks 8.30.1, **full git history**, `--redact` | **any** finding | Zero tolerance: a committed credential is usable immediately and stays in every clone. Values are never printed. Historical, already-rotated findings are fingerprinted in `.gitleaksignore`. |
| 3. SAST | Semgrep 1.186.0: `.semgrep.yml` + `p/owasp-top-ten` | any **ERROR**-severity finding | ERROR = exploitable pattern (SQL built from strings, the Jinja2 safe filter, `innerHTML`, secret fallbacks, `debug=True`). WARNING (heuristic IDOR rule) is reported but does not block, to avoid alert fatigue and rule bypassing. |
| 4. Dependencies + config | Trivy fs (vuln, secret, misconfig) | any **HIGH/CRITICAL** with a released fix | Known-exploitable libraries and Dockerfile/Kubernetes misconfigurations. Unfixed CVEs (`ignore-unfixed`) cannot be remediated by the team; they are tracked in the report instead. |
| 5. Image | Trivy image + hygiene checks | HIGH/CRITICAL with fix; image not UID 10001; `.git`, `.env`, tests or pip in the image | The runtime image is what is attacked; OS packages and bundled libraries are scanned. |
| 6-7. Deploy + DAST | `dast/run_dast.py`, OWASP ZAP baseline | any **confirmed** exploit; any ZAP rule set to `FAIL` in `dast/zap-baseline.conf` | Proves the running container resists the attacks. ZAP warnings (`-I`) are reported only. |
| 8. Kubernetes audit | `scripts/validate_k8s_manifests.py` | any failed control | Non-root, read-only rootfs, dropped capabilities, default-deny NetworkPolicy, **no secret values in manifests**. |
| 9. kind deployment | `scripts/deploy_k8s.sh` on kind | *non-blocking* | Integration smoke test through the NetworkPolicies; marked non-blocking because it depends on the runner. |

## 3. Why LOW/MEDIUM do not block

1. Blocking on everything creates noise; developers then disable rules or add blanket suppressions.
2. Low/medium findings are logged and must be fixed within 14 days (tracked in the issue tracker).
3. Exceptions are explicit and reviewable: a fingerprint in `.gitleaksignore`, a justified `WARN` in
   `zap-baseline.conf`, or a documented `# nosemgrep: <rule-id>` with a reason - never a silent bypass.

## 4. Evidence that the pipeline blocks (same tools, both versions)

| Check | `v1.0-vulnerable` | `main` | Evidence file |
| :--- | :--- | :--- | :--- |
| Semgrep (ERROR) | 7 findings, exit 1 | 0, exit 0 | `docs/evidence/semgrep_*` |
| Gitleaks | 34 findings, exit 1 | 0, exit 0 | `docs/evidence/gitleaks_*` |
| Trivy config (HIGH) | 1 (KSV-0014) | 0 | `docs/evidence/trivy_config_before_v1.0-vulnerable.txt` |
| DAST probes | 5 confirmed, exit 1 | 0, exit 0 | `docs/evidence/dast_*` |

Live demonstration: `python scripts/demo_inject.py secret plant` (or `sqli plant`) creates a prepared,
fictional flaw; the local runner and the GitHub pipeline both fail; `... remove` fixes it and they pass again
(see `docs/final_demonstration_guide.md`).

## 5. Limitations

A green pipeline does **not** prove the application is secure. Pattern-based SAST misses business-logic flaws;
SCA only knows published CVEs; secret scanners miss low-entropy or split secrets; our DAST probes cover known
cases and ZAP baseline is passive. Manual review and threat modelling remain necessary.
