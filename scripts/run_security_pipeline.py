#!/usr/bin/env python3
"""
SecDesk local security pipeline - runs the SAME real tools and blocking policy
as CI (.github/workflows/devsecops.yml), for live demos and pre-push checks.

  Stage 1  pytest                     any failing test            -> BLOCK
  Stage 2  Gitleaks (secrets)         any finding                 -> BLOCK
  Stage 3  Semgrep (SAST)             any ERROR-severity finding  -> BLOCK
  Stage 4  Trivy fs (deps + config)   any HIGH/CRITICAL           -> BLOCK
  Stage 5  K8s manifest audit         any failed control          -> BLOCK

Tools are taken from PATH, or run through Docker when not installed.
Gitleaks/Trivy scan a snapshot of the files git would publish (tracked +
untracked-but-not-ignored), so a git-ignored local .env never trips the gate
while a newly created, not-yet-committed leak does.

Exit code: 0 = all gates passed, 1 = blocked by policy, 2 = a tool is missing.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAST_TARGETS = ["app", "dast", "scripts", "run.py"]
DOCKER_IMAGES = {
    "gitleaks": "zricethezav/gitleaks:v8.30.1",
    "semgrep": "semgrep/semgrep:1.186.0",
    "trivy": "aquasec/trivy:0.76.2",
}

sys.stdout.reconfigure(line_buffering=True)  # keep our lines ordered with tool output
if os.name == "nt":
    os.system("")  # enable ANSI colours in the Windows console

G, R, Y, B, X = "\033[92m", "\033[91m", "\033[93m", "\033[1m", "\033[0m"


class ToolMissing(Exception):
    pass


def tool_cmd(name, mount):
    """Return the argv prefix to run a tool natively or via Docker."""
    exe = shutil.which(name)
    if exe:
        return [exe], (lambda p: str(p))
    if shutil.which("docker"):
        image = DOCKER_IMAGES[name]
        cache = ["-v", "secdesk-trivy-cache:/root/.cache/trivy"] if name == "trivy" else []
        prefix = ["docker", "run", "--rm", "-v", f"{mount}:/src", "-w", "/src", *cache, image]
        if name == "semgrep":
            prefix.append("semgrep")
        return prefix, (lambda p: "/src/" + Path(p).relative_to(mount).as_posix() if Path(p) != Path(mount) else "/src")
    raise ToolMissing(f"'{name}' is not installed and Docker is not available "
                      f"(install it, or start Docker Desktop)")


def publishable_snapshot():
    """Copy the files git would publish into a temp dir (respects .gitignore)."""
    out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
                         cwd=ROOT, capture_output=True, check=True).stdout.decode()
    snap = Path(tempfile.mkdtemp(prefix="secdesk-scan-"))
    for rel in filter(None, out.split("\0")):
        src = ROOT / rel
        if src.is_file():
            dst = snap / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    for cfg in (".gitleaks.toml", ".gitleaksignore", "trivy.yaml"):
        if (ROOT / cfg).exists():
            shutil.copy2(ROOT / cfg, snap / cfg)
    return snap


def run(cmd, cwd=ROOT):
    print(f"    $ {' '.join(cmd)}")
    # argv list built from fixed tool names and repo paths, never a shell string or user input
    return subprocess.run(cmd, cwd=cwd).returncode  # nosemgrep: dangerous-subprocess-use-audit


def stage_tests(_):
    return run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"]) == 0


def stage_gitleaks(snap):
    cmd, path = tool_cmd("gitleaks", snap)
    return run(cmd + ["dir", "--config", path(snap / ".gitleaks.toml"), "--redact", "--verbose",
                      "--no-banner", path(snap)], cwd=snap) == 0


def stage_semgrep(_, registry=False):
    cmd, path = tool_cmd("semgrep", ROOT)
    args = ["scan", "--metrics=off", "--disable-version-check", "--config", path(ROOT / ".semgrep.yml")]
    if registry:
        args += ["--config", "p/owasp-top-ten"]
    args += ["--severity", "ERROR", "--error"] + [path(ROOT / t) for t in SAST_TARGETS]
    return run(cmd + args) == 0


def stage_trivy(snap):
    cmd, path = tool_cmd("trivy", snap)
    return run(cmd + ["fs", "--config", path(snap / "trivy.yaml"), "--exit-code", "1",
                      "--severity", "HIGH,CRITICAL", path(snap)], cwd=snap) == 0


def stage_k8s(_):
    ok = run([sys.executable, str(ROOT / "scripts" / "validate_k8s_manifests.py")]) == 0
    return ok and run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                       "tests/test_container_security.py"]) == 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--registry", action="store_true", help="also use Semgrep's p/owasp-top-ten (needs internet)")
    ap.add_argument("--skip-trivy", action="store_true", help="skip Trivy (offline: it downloads a CVE database)")
    ap.add_argument("--fail-fast", action="store_true", help="stop at the first blocked gate")
    args = ap.parse_args()

    print(f"{B}=== SecDesk security pipeline (local, real tools) ==={X}\n")
    snap = publishable_snapshot()
    stages = [
        ("1 Tests (pytest)", stage_tests),
        ("2 Secrets (Gitleaks)", stage_gitleaks),
        ("3 SAST (Semgrep)", lambda s: stage_semgrep(s, args.registry)),
        ("4 Deps+config (Trivy fs)", None if args.skip_trivy else stage_trivy),
        ("5 K8s + container audit", stage_k8s),
    ]
    results, exit_code = [], 0
    try:
        for name, fn in stages:
            print(f"{B}[*] Stage {name}{X}")
            if fn is None:
                results.append((name, "SKIPPED")); print(f"    {Y}skipped{X}\n"); continue
            try:
                ok = fn(snap)
            except ToolMissing as exc:
                results.append((name, "TOOL MISSING")); exit_code = max(exit_code, 2)
                print(f"    {Y}{exc}{X}\n"); continue
            results.append((name, "PASSED" if ok else "BLOCKED"))
            print(f"    {G + 'PASSED' if ok else R + 'BLOCKED by policy'}{X}\n")
            if not ok:
                exit_code = 1
                if args.fail_fast:
                    break
    finally:
        shutil.rmtree(snap, ignore_errors=True)

    print(f"{B}=== Summary ==={X}")
    for name, status in results:
        colour = G if status == "PASSED" else (R if status == "BLOCKED" else Y)
        print(f"  {name:<28} {colour}{status}{X}")
    verdict = {0: f"{G}PIPELINE PASSED (exit 0){X}",
               1: f"{R}PIPELINE FAILED - deployment blocked by security policy (exit 1){X}",
               2: f"{Y}PIPELINE INCOMPLETE - a scanner could not run (exit 2){X}"}[exit_code]
    print(f"\n{B}>>> {verdict}\n")
    print("Note: passing these gates does not prove the application is secure - see report, 'Limitations'.")
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
