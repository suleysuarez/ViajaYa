
import os
import subprocess
import tempfile
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]

with (ROOT / ".github/workflows/cd.yml").open(
    encoding="utf-8-sig"
) as file:
    workflow = yaml.safe_load(file)

steps = {
    step["name"]: step["run"]
    for step in workflow["jobs"]["deploy-backend"]["steps"]
    if "run" in step
}

SHA = "a" * 40

MOCK_CURL = """#!/usr/local/bin/python
import os
import sys
from pathlib import Path

args = sys.argv[1:]

if os.environ.get("MOCK_NETWORK_ERROR") == "1":
    sys.exit(28)

body = os.environ["MOCK_BODY"]
status = os.environ["MOCK_HTTP"]

if "--output" in args:
    target = args[args.index("--output") + 1]
    Path(target).write_text(body, encoding="utf-8")
else:
    print(body, end="")

if "--fail" in args and int(status) >= 400:
    sys.exit(22)

if "--write-out" in args:
    print(status, end="")
"""

cases = [
    (
        "Render acepta despliegue",
        "Trigger Render deployment",
        "200",
        '{"deploy":{"id":"dep-test"}}',
        True,
    ),
    (
        "Render sin identificador",
        "Trigger Render deployment",
        "200",
        '{"deploy":{}}',
        False,
    ),
    (
        "Render en cola",
        "Trigger Render deployment",
        "202",
        "{}",
        False,
    ),
    (
        "Render error de servidor",
        "Trigger Render deployment",
        "500",
        "{}",
        False,
    ),
    (
        "Render live con SHA correcto",
        "Wait for Render deployment",
        "200",
        f'{{"status":"live","commit":{{"id":"{SHA}"}}}}',
        True,
    ),
    (
        "Render live con SHA incorrecto",
        "Wait for Render deployment",
        "200",
        '{"status":"live","commit":{"id":"incorrecto"}}',
        False,
    ),
    (
        "Render build fallido",
        "Wait for Render deployment",
        "200",
        '{"status":"build_failed"}',
        False,
    ),
    (
        "Render cancelado",
        "Wait for Render deployment",
        "200",
        '{"status":"canceled"}',
        False,
    ),
    (
        "Render tiempo de espera agotado",
        "Wait for Render deployment",
        "200",
        '{"status":"build_in_progress"}',
        False,
    ),
    (
        "Smoke test correcto",
        "Backend smoke test",
        "200",
        '{"status":"ok"}',
        True,
    ),
    (
        "Smoke test estado incorrecto",
        "Backend smoke test",
        "200",
        '{"status":"error"}',
        False,
    ),
    (
        "Smoke test HTML invalido",
        "Backend smoke test",
        "200",
        "<html>Error</html>",
        False,
    ),
    (
        "Smoke test HTTP 404",
        "Backend smoke test",
        "404",
        '{"status":"ok"}',
        False,
    ),
    (
        "Smoke test HTTP 500",
        "Backend smoke test",
        "500",
        "{}",
        False,
    ),
    (
        "Smoke test HTTP 503",
        "Backend smoke test",
        "503",
        "{}",
        False,
    ),
    (
        "Smoke test HTTP 201",
        "Backend smoke test",
        "201",
        '{"status":"ok"}',
        False,
    ),
    (
        "Smoke test sin conexion",
        "Backend smoke test",
        "000",
        "",
        False,
    ),
]

passed = 0

with tempfile.TemporaryDirectory() as directory:
    temp = Path(directory)

    curl = temp / "curl"
    curl.write_text(MOCK_CURL, encoding="utf-8")
    curl.chmod(0o755)

    sleep = temp / "sleep"
    sleep.write_text("#!/bin/sh\nexit 0\n")
    sleep.chmod(0o755)

    output = temp / "github_output"

    for name, step, http, body, expected in cases:
        output.write_text("", encoding="utf-8")

        env = {
            "PATH": f"{temp}:{os.environ['PATH']}",
            "HOME": directory,
            "MOCK_HTTP": http,
            "MOCK_BODY": body,
            "MOCK_NETWORK_ERROR": "1" if http == "000" else "0",
            "RENDER_DEPLOY_HOOK": "https://example.invalid/deploy?key=test",
            "RENDER_API_KEY": "fake-test-token",
            "RENDER_SERVICE_ID": "srv-test",
            "DEPLOY_ID": "dep-test",
            "DEPLOY_SHA": SHA,
            "BACKEND_HEALTH_URL": "https://example.invalid/health",
            "GITHUB_OUTPUT": str(output),
        }

        result = subprocess.run(
            ["bash", "-c", steps[step]],
            env=env,
            capture_output=True,
            text=True,
            timeout=90,
        )

        success = (result.returncode == 0) == expected

        if step == "Trigger Render deployment" and expected:
            success = success and (
                "deploy_id=dep-test" in output.read_text()
            )

        if success:
            passed += 1
            print(f"[PASS] {name}")
        else:
            print(f"[FAIL] {name}")
            print(result.stdout)
            print(result.stderr)


migration_cases = [
    ("Migraciones correctas", "", True),
    ("Fallo en upgrade", "upgrade", False),
    ("Fallo en current", "current", False),
    ("Fallo en check", "check", False),
    ("DATABASE_URL ausente", "missing_db", False),
]

MOCK_PYTHON = """#!/bin/sh
if [ "$3" = "$FAIL_MIGRATION" ]; then
    exit 1
fi
exit 0
"""

with tempfile.TemporaryDirectory() as directory:
    temp = Path(directory)

    curl = temp / "curl"
    curl.write_text(MOCK_CURL, encoding="utf-8")
    curl.chmod(0o755)

    python = temp / "python"
    python.write_text(MOCK_PYTHON, encoding="utf-8")
    python.chmod(0o755)

    output = temp / "github_output"

    for name, failure, expected in migration_cases:
        output.write_text("", encoding="utf-8")

        env = {
            "PATH": f"{temp}:{os.environ['PATH']}",
            "HOME": directory,
            "FAIL_MIGRATION": failure,
            "DATABASE_URL": (
                "" if failure == "missing_db"
                else "postgresql://fake-test/database"
            ),
            "APP_ENV": "production",
            "MOCK_HTTP": "200",
            "MOCK_BODY": '{"deploy":{"id":"dep-test"}}',
            "RENDER_DEPLOY_HOOK": (
                "https://example.invalid/deploy?key=test"
            ),
            "DEPLOY_SHA": SHA,
            "GITHUB_OUTPUT": str(output),
        }

        script = (
            steps["Apply production migrations"]
            + "\n"
            + steps["Trigger Render deployment"]
        )

        result = subprocess.run(
            ["bash", "-c", script],
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )

        deploy_triggered = (
            "deploy_id=dep-test" in output.read_text()
        )

        success = (
            (result.returncode == 0) == expected
            and deploy_triggered == expected
        )

        if success:
            passed += 1
            print(f"[PASS] {name}")
        else:
            print(f"[FAIL] {name}")
            print(result.stdout)
            print(result.stderr)

total = len(cases) + len(migration_cases)

print(f"\nResultado: {passed}/{total} pruebas aprobadas")

raise SystemExit(0 if passed == total else 1)

