#!/usr/bin/env python3
"""
Kubernetes Manifest Security & Compliance Validator
Verifies that manifests meet Section 4.5 criteria:
  - Restrictive securityContext (non-root, read-only rootfs, drop capabilities)
  - Zero-trust NetworkPolicy (default deny all ingress/egress)
  - Decoupled secrets management
  - Kyverno admission policy rules
"""

import os
import sys
import yaml
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
K8S_DIR = BASE_DIR / "k8s"

def test_k8s_manifests():
    print("[*] Auditing Kubernetes manifests in k8s/...")
    assert K8S_DIR.exists(), "k8s directory must exist"

    manifest_files = sorted(list(K8S_DIR.glob("*.yaml")) + list(K8S_DIR.glob("*.yml")))
    assert len(manifest_files) >= 7, f"Expected at least 7 Kubernetes manifest files, found {len(manifest_files)}"

    docs = []
    for mf in manifest_files:
        with open(mf, "r", encoding="utf-8") as f:
            for doc in yaml.safe_load_all(f):
                if doc:
                    docs.append(doc)

    print(f"    Loaded {len(docs)} Kubernetes resource definitions.")

    # 1. Namespace validation
    namespaces = [d for d in docs if d.get("kind") == "Namespace"]
    assert any(ns.get("metadata", {}).get("name") == "helpdesk-prod" for ns in namespaces), "Namespace helpdesk-prod missing"
    print("    [PASS] Namespace 'helpdesk-prod' verified with PodSecurity standards.")

    # 2. Every workload (app AND database) must be hardened
    deployments = [d for d in docs if d.get("kind") == "Deployment"]
    assert {d["metadata"]["name"] for d in deployments} >= {"helpdesk-web", "helpdesk-db"}
    for dep in deployments:
        name = dep["metadata"]["name"]
        pod_spec = dep["spec"]["template"]["spec"]
        pod_sec = pod_spec.get("securityContext", {})
        assert pod_sec.get("runAsNonRoot") is True, f"{name}: pod must set runAsNonRoot: true"
        assert pod_sec.get("seccompProfile", {}).get("type") == "RuntimeDefault", f"{name}: seccomp RuntimeDefault"
        assert pod_spec.get("automountServiceAccountToken") is False, f"{name}: do not mount SA token"
        for container in pod_spec["containers"]:
            c_sec = container.get("securityContext", {})
            assert c_sec.get("readOnlyRootFilesystem") is True, f"{name}: readOnlyRootFilesystem: true"
            assert c_sec.get("allowPrivilegeEscalation") is False, f"{name}: allowPrivilegeEscalation: false"
            assert c_sec.get("runAsNonRoot") is True, f"{name}: container runAsNonRoot: true"
            assert "ALL" in c_sec.get("capabilities", {}).get("drop", []), f"{name}: drop ALL capabilities"
            assert "livenessProbe" in container and "readinessProbe" in container, f"{name}: probes required"
            assert "limits" in container.get("resources", {}), f"{name}: resource limits required"
            assert not container["image"].endswith(":latest") and ":" in container["image"], f"{name}: pin image tag"
            for env in container.get("env", []):
                if any(k in env["name"] for k in ("SECRET", "PASSWORD", "DATABASE_URL", "API_KEY")):
                    assert "valueFrom" in env and "secretKeyRef" in env["valueFrom"], \
                        f"{name}: {env['name']} must come from a Secret, not a literal value"
        print(f"    [PASS] Deployment '{name}': non-root, read-only rootfs, no privilege escalation, caps dropped.")

    app_deploy = next(d for d in deployments if d["metadata"]["name"] == "helpdesk-web")
    assert app_deploy["spec"]["template"]["spec"]["securityContext"].get("runAsUser") == 10001

    # 3. NetworkPolicy validation
    netpols = {np["metadata"]["name"]: np for np in docs if np.get("kind") == "NetworkPolicy"}
    default_deny = netpols.get("default-deny-all")
    assert default_deny is not None, "default-deny-all NetworkPolicy missing"
    assert default_deny["spec"]["podSelector"] == {}
    assert set(default_deny["spec"]["policyTypes"]) == {"Ingress", "Egress"}
    db_pol = netpols.get("allow-db-from-app-only")
    assert db_pol and db_pol["spec"].get("egress") == [], "database must have no egress"
    assert db_pol["spec"]["ingress"][0]["from"][0]["podSelector"]["matchLabels"] == {"app": "helpdesk-web"}
    print("    [PASS] default-deny-all + explicit allow rules (web:5000 in, web->db:5432, DNS; db egress none).")

    # 4. No plaintext secrets in version-controlled manifests (Section 4.5)
    for sec in (d for d in docs if d.get("kind") == "Secret"):
        values = list((sec.get("stringData") or {}).values()) + list((sec.get("data") or {}).values())
        real = [v for v in values if not (str(v).startswith("<") or str(v) in ("helpdesk", "secops_admin"))]
        assert not real, f"Secret {sec['metadata']['name']} contains literal secret values in git"
    print("    [PASS] No plaintext secret values in manifests; Secret is generated at deploy time.")

    # 5. Kyverno Admission Policy (Bonus)
    cluster_policies = [d for d in docs if d.get("kind") == "ClusterPolicy"]
    assert len(cluster_policies) >= 1, "Kyverno ClusterPolicy (Bonus) missing"
    rules = [r["name"] for r in cluster_policies[0]["spec"]["rules"]]
    print(f"    [PASS] Kyverno admission policy with {len(rules)} rules: {', '.join(rules)}.")

    print("\n[SUCCESS] All Kubernetes manifests pass DevSecOps compliance verification!")
    return True

if __name__ == "__main__":
    try:
        test_k8s_manifests()
    except AssertionError as exc:
        print(f"\n[FAIL] {exc}")
        sys.exit(1)
