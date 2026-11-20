import os
import re
import yaml

def test_dockerfile_multistage_and_hardening():
    """Verify Dockerfile conforms to Section 4.1 multi-stage and hardening criteria."""
    dockerfile_path = os.path.join(os.path.dirname(__file__), "..", "Dockerfile")
    assert os.path.exists(dockerfile_path), "Dockerfile must exist at repository root"

    with open(dockerfile_path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Multi-stage build check
    from_matches = re.findall(r"^FROM\s+([^\s]+)", content, re.MULTILINE)
    assert len(from_matches) >= 2, f"Dockerfile must use multi-stage build, found {len(from_matches)} stages"
    assert "alpine" in from_matches[-1].lower(), "Runtime stage should use minimal Alpine base"

    # 2. Non-root user check
    user_match = re.search(r"^USER\s+(\d+|[a-zA-Z0-9_-]+)", content, re.MULTILINE)
    assert user_match is not None, "Dockerfile must define an explicit unprivileged USER"
    user_val = user_match.group(1)
    assert user_val in ["10001", "appuser"], f"Expected non-root user (10001/appuser), got: {user_val}"

    # 3. Healthcheck defined
    assert "HEALTHCHECK" in content, "Dockerfile should define a container HEALTHCHECK"

    # 4. No embedded secrets in Dockerfile
    forbidden_terms = ["password=", "secret_key=", "api_key="]
    for line in content.splitlines():
        if line.strip().startswith("#"):
            continue
        for term in forbidden_terms:
            assert term not in line.lower(), f"Potential embedded credential found in Dockerfile: {line}"

def test_dockerignore_exclusions():
    """Verify .dockerignore keeps .git, secrets and databases out of the image."""
    dockerignore_path = os.path.join(os.path.dirname(__file__), "..", ".dockerignore")
    assert os.path.exists(dockerignore_path), ".dockerignore must exist"
    with open(dockerignore_path, "r", encoding="utf-8") as f:
        ignored = [line.strip() for line in f if line.strip() and not line.startswith("#")]

    assert ignored[0] == "*", "context should be deny-by-default (allowlist)"
    assert "!requirements.txt" in ignored, "requirements.txt must be in the build context"
    for forbidden in (".git", ".env", "tests", "docs"):
        assert f"!{forbidden}" not in ignored and f"!{forbidden}/" not in ignored
    assert ".git" in ignored and ".env" in ignored
    assert any("db" in item or "sqlite" in item for item in ignored)


def test_dockerfile_runtime_has_no_secrets_or_dev_tools():
    dockerfile = open(os.path.join(os.path.dirname(__file__), "..", "Dockerfile"), encoding="utf-8").read()
    runtime = dockerfile.split("FROM python:3.12-alpine\n", 1)[1]
    assert "pip uninstall" in runtime, "pip should be removed from the runtime image"
    assert "requirements-dev" not in dockerfile, "test dependencies must not be installed in the image"
    assert "SECRET" not in runtime.upper().replace("NO SECRETS", ""), "no secret env in the image"


def test_docker_compose_security_standards():
    """Verify docker-compose.yml defines securityContext and isolation."""
    compose_path = os.path.join(os.path.dirname(__file__), "..", "docker-compose.yml")
    assert os.path.exists(compose_path), "docker-compose.yml must exist"

    with open(compose_path, "r", encoding="utf-8") as f:
        compose_cfg = yaml.safe_load(f)

    assert "services" in compose_cfg
    assert "helpdesk-web" in compose_cfg["services"]

    web = compose_cfg["services"]["helpdesk-web"]
    assert web.get("read_only") is True, "Service should run with read_only root filesystem"
    assert "10001" in str(web.get("user")), "Service must specify non-root user (10001)"
    assert "ALL" in web.get("cap_drop", []), "Service should drop ALL Linux capabilities"
    assert "no-new-privileges:true" in web.get("security_opt", []), "Service should prevent privilege escalation"
    assert "healthcheck" in web, "Service should include healthcheck"

    # Secrets must be injected, never defaulted, in compose
    raw = open(compose_path, encoding="utf-8").read()
    assert "fictional" not in raw.lower()
    assert "${SECRET_KEY:?" in raw, "SECRET_KEY must be required (no default)"
    # Database is not published on the host
    assert "ports" not in compose_cfg["services"]["helpdesk-db"]
