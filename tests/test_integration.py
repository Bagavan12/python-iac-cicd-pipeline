"""End-to-end tests: set up and start the real app with scripts/setup.py,
then check it over HTTP.

These start a real server on port 5000, so they only run when asked for:

    .venv\\Scripts\\python.exe -m pytest -m integration
"""

import json
import socket
import subprocess
import sys
import urllib.request

import pytest

from conftest import PROJECT_ROOT

pytestmark = pytest.mark.integration

SETUP = PROJECT_ROOT / "scripts" / "setup.py"
BASE_URL = "http://127.0.0.1:5000"


def run_setup(*args):
    """Run setup.py with the given options and return the finished process."""
    return subprocess.run([sys.executable, str(SETUP), *args],
                          capture_output=True, text=True, timeout=300)


def port_in_use():
    try:
        with socket.create_connection(("127.0.0.1", 5000), timeout=1):
            return True
    except OSError:
        return False


def get(path):
    with urllib.request.urlopen(BASE_URL + path, timeout=5) as response:
        return response.status, response.read().decode("utf-8")


@pytest.fixture
def running_app():
    """Start the app with setup.py --detach and stop it afterwards."""
    if port_in_use():
        pytest.skip("Port 5000 is already in use; stop the app first "
                    "(py scripts\\setup.py --stop)")
    result = run_setup("--detach")
    assert result.returncode == 0, result.stdout + result.stderr
    yield result
    run_setup("--stop")


def test_setup_starts_app_and_endpoints_respond(running_app):
    status, page = get("/")
    assert status == 200
    assert "Selera Corner" in page

    status, body = get("/health")
    assert status == 200
    assert json.loads(body) == {"status": "ok"}


def test_second_run_changes_nothing(running_app):
    result = run_setup("--detach")
    assert result.returncode == 0
    for expected in ("keeping your settings", "reusing it",
                     "skipping install", "already running"):
        assert expected in result.stdout
    assert "Created" not in result.stdout


def test_stop_frees_the_port(running_app):
    result = run_setup("--stop")
    assert result.returncode == 0
    assert "The app has stopped" in result.stdout
    assert not port_in_use()
