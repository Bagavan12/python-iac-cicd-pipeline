"""Infrastructure-as-Code setup script for the Selera Corner Flask app.

This script prepares a reproducible local environment for the existing
application and then starts it:

1. Validate the environment (Python version, prerequisites, project files).
2. Create the directories and configuration the project needs.
3. Create (or reuse) a project-local virtual environment in ``.venv``.
4. Install dependencies from ``requirements.txt`` into that environment.
5. Start ``app.py`` with the virtual environment's Python, unless the app
   is already running.

Every step checks the current state first and only changes what is missing,
so running the script again is safe (idempotent).

Usage, from the project root in Windows PowerShell:

    py scripts\\setup.py              # set up, then run the app here
    py scripts\\setup.py --detach     # set up, then run it in the background
    py scripts\\setup.py --stop       # stop the app started by this script
    py scripts\\setup.py --no-start   # set up only, do not start the app
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Sequence

MIN_PYTHON = (3, 9)

# The project root is the parent of the scripts/ folder, so the script works
# no matter which directory it is run from.
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# app.py hard-codes app.run(host="127.0.0.1", port=5000). These values must
# match it; the setup script uses them for health checks only.
APP_HOST = "127.0.0.1"
APP_PORT = 5000
APP_URL = f"http://{APP_HOST}:{APP_PORT}/"
HEALTH_URL = f"{APP_URL}health"

REQUIRED_FILES = ("app.py", "requirements.txt", "templates/index.html")
REQUIRED_DIRS = ("templates", "static")
MANAGED_DIRS = ("config", "logs")

CONFIG_EXAMPLE = Path("config") / "app.env.example"
CONFIG_FILE = Path("config") / "app.env"
PID_FILE = Path("logs") / "app.pid"
APP_LOG = Path("logs") / "app.log"
SETUP_LOG = Path("logs") / "setup.log"
VENV_DIR = Path(".venv")
# Stores a hash of requirements.txt so unchanged dependencies are not
# reinstalled on every run.
REQUIREMENTS_MARKER = VENV_DIR / ".requirements.sha256"

# Used only when config/app.env.example is missing (it is normally in Git).
DEFAULT_CONFIG = """\
# Settings for scripts/setup.py (the IaC setup script).
# setup.py copies this file to config/app.env the first time it runs.
# Edit config/app.env (ignored by Git), not this example file.
# Never put passwords, tokens or other secrets in files committed to Git.
#
# The app's host and port are fixed in app.py (127.0.0.1:5000).

# Seconds to wait for the app's /health endpoint after starting it.
STARTUP_TIMEOUT_SECONDS=20

# Detail of setup.py's log output: DEBUG, INFO, WARNING or ERROR.
LOG_LEVEL=INFO
"""

# Exit codes. 2 is left for argparse, which uses it for invalid arguments.
EXIT_OK = 0
EXIT_UNEXPECTED = 1
EXIT_ENVIRONMENT = 3
EXIT_FILESYSTEM = 4
EXIT_DEPENDENCIES = 5
EXIT_STARTUP = 6
EXIT_PORT_IN_USE = 7
EXIT_INTERRUPTED = 130

IS_WINDOWS = os.name == "nt"

log = logging.getLogger("setup")


class SetupError(Exception):
    """A failure with a user-facing message and a specific exit code."""

    def __init__(self, message: str, exit_code: int) -> None:
        super().__init__(message)
        self.exit_code = exit_code


@dataclass
class Settings:
    """Settings read from config/app.env."""

    startup_timeout: int = 20
    log_level: str = "INFO"


# --------------------------------------------------------------------------
# Step 1: environment validation
# --------------------------------------------------------------------------

def check_python_version(version: Optional[Sequence[int]] = None) -> None:
    """Fail if the running Python is older than MIN_PYTHON.

    ``version`` can be passed in to test the check without another Python.
    """
    current = tuple(version if version is not None else sys.version_info[:3])
    if current[:2] < MIN_PYTHON:
        found = ".".join(str(part) for part in current)
        needed = ".".join(str(part) for part in MIN_PYTHON)
        raise SetupError(
            f"Python {found} is not supported; Python {needed} or later is "
            f"required. Install it from https://www.python.org/downloads/ "
            f"(or run: winget install Python.Python.3.12), then run this "
            f"script with: py scripts\\setup.py",
            EXIT_ENVIRONMENT,
        )
    log.info("Python %s is supported", ".".join(str(p) for p in current))


def check_prerequisites() -> None:
    """Fail if the standard-library modules needed for a venv are missing."""
    for module in ("venv", "ensurepip"):
        try:
            __import__(module)
        except ImportError:
            raise SetupError(
                f"The Python module '{module}' is not available, so a virtual "
                f"environment cannot be created. On Windows, reinstall Python "
                f"from python.org with pip enabled. On Debian/Ubuntu, run: "
                f"sudo apt install python3-venv",
                EXIT_ENVIRONMENT,
            ) from None
    log.info("Prerequisites found: venv, ensurepip")


def check_project_files(root: Path) -> None:
    """Fail if the application files this script depends on are missing."""
    if not root.is_dir():
        raise SetupError(f"Project directory not found: {root}",
                         EXIT_ENVIRONMENT)
    missing = [name for name in REQUIRED_FILES if not (root / name).is_file()]
    missing += [f"{name}/" for name in REQUIRED_DIRS
                if not (root / name).is_dir()]
    if missing:
        raise SetupError(
            f"Required project files are missing from {root}: "
            f"{', '.join(missing)}. Make sure you are using a complete copy "
            f"of the repository (git clone or git pull), then try again.",
            EXIT_ENVIRONMENT,
        )
    log.info("Project files found in %s", root)


# --------------------------------------------------------------------------
# Step 2: directories and configuration
# --------------------------------------------------------------------------

def ensure_directories(root: Path) -> None:
    """Create the managed directories if they do not exist yet."""
    for name in MANAGED_DIRS:
        path = root / name
        if path.is_dir():
            log.info("Directory exists, keeping it: %s", name)
            continue
        if path.exists():
            raise SetupError(
                f"'{name}' exists but is a file, not a directory. Rename or "
                f"move it, then run the script again.",
                EXIT_FILESYSTEM,
            )
        try:
            path.mkdir(parents=True)
        except OSError as exc:
            raise SetupError(
                f"Cannot create directory {path}: {exc}. Check that you have "
                f"write permission to the project folder.",
                EXIT_FILESYSTEM,
            ) from exc
        log.info("Created directory: %s", name)


def ensure_config(root: Path) -> Path:
    """Create the example and local config files only if they are missing.

    Existing files are never overwritten, so local edits are preserved.
    Returns the path of the local config file.
    """
    example = root / CONFIG_EXAMPLE
    config = root / CONFIG_FILE
    try:
        if example.exists():
            log.info("Config example exists, keeping it: %s",
                     CONFIG_EXAMPLE.as_posix())
        else:
            example.write_text(DEFAULT_CONFIG, encoding="utf-8")
            log.info("Created config example: %s", CONFIG_EXAMPLE.as_posix())

        if config.exists():
            log.info("Config exists, keeping your settings: %s",
                     CONFIG_FILE.as_posix())
        else:
            shutil.copyfile(example, config)
            log.info("Created config from example: %s",
                     CONFIG_FILE.as_posix())
    except OSError as exc:
        raise SetupError(
            f"Cannot write configuration in {root / 'config'}: {exc}. Check "
            f"that you have write permission to the project folder.",
            EXIT_FILESYSTEM,
        ) from exc
    return config


def load_settings(config: Path) -> Settings:
    """Read KEY=VALUE lines from the config file into Settings."""
    values = {}
    try:
        lines = config.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise SetupError(f"Cannot read {config}: {exc}",
                         EXIT_FILESYSTEM) from exc
    for number, line in enumerate(lines, start=1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition("=")
        if not sep:
            log.warning("Ignoring line %d in %s (expected KEY=VALUE): %s",
                        number, config.name, line)
            continue
        values[key.strip()] = value.strip()

    settings = Settings()
    if "STARTUP_TIMEOUT_SECONDS" in values:
        raw = values["STARTUP_TIMEOUT_SECONDS"]
        if not raw.isdigit() or int(raw) <= 0:
            raise SetupError(
                f"STARTUP_TIMEOUT_SECONDS in {config} must be a positive "
                f"whole number, got '{raw}'. Fix the value and try again.",
                EXIT_ENVIRONMENT,
            )
        settings.startup_timeout = int(raw)
    if "LOG_LEVEL" in values:
        level = values["LOG_LEVEL"].upper()
        if level in ("DEBUG", "INFO", "WARNING", "ERROR"):
            settings.log_level = level
        else:
            log.warning("Unknown LOG_LEVEL '%s' in %s; using INFO",
                        values["LOG_LEVEL"], config.name)
    return settings


# --------------------------------------------------------------------------
# Steps 3 and 4: virtual environment and dependencies
# --------------------------------------------------------------------------

def venv_python(root: Path) -> Path:
    """Return the path of the Python executable inside .venv."""
    if IS_WINDOWS:
        return root / VENV_DIR / "Scripts" / "python.exe"
    return root / VENV_DIR / "bin" / "python"


def run_command(command: Sequence[str], cwd: Path, failure: str,
                exit_code: int) -> subprocess.CompletedProcess:
    """Run a command, raising SetupError with its output if it fails.

    Commands are passed as a list (not a shell string), so paths with
    spaces work and nothing is interpreted by a shell.
    """
    command = [str(part) for part in command]
    log.debug("Running: %s", subprocess.list2cmdline(command))
    try:
        result = subprocess.run(
            command, cwd=cwd, capture_output=True,
            text=True, check=False,
        )
    except OSError as exc:
        raise SetupError(f"{failure}: {exc}", exit_code) from exc
    if result.stdout:
        log.debug(result.stdout.rstrip())
    if result.returncode != 0:
        output = (result.stderr or result.stdout).strip().splitlines()
        details = "\n".join(output[-15:]) or "(no output)"
        raise SetupError(
            f"{failure} (exit code {result.returncode}). Output:\n{details}",
            exit_code,
        )
    return result


def venv_is_usable(python: Path) -> bool:
    """Return True if the venv's Python starts and has pip."""
    try:
        result = subprocess.run(
            [str(python), "-m", "pip", "--version"],
            capture_output=True, text=True, check=False,
        )
    except OSError:
        return False
    return result.returncode == 0


def ensure_virtualenv(root: Path, recreate: bool = False) -> Path:
    """Create .venv if needed and return the path of its Python.

    An existing, working .venv is reused. A broken one is only deleted when
    the user asks for it with --recreate-venv, so nothing is removed
    unexpectedly.
    """
    venv_dir = root / VENV_DIR
    python = venv_python(root)

    if recreate and venv_dir.exists():
        log.info("Deleting .venv as requested (--recreate-venv)")
        try:
            shutil.rmtree(venv_dir)
        except OSError as exc:
            raise SetupError(
                f"Cannot delete {venv_dir}: {exc}. Stop the app (and any "
                f"terminal using .venv), then try again.",
                EXIT_FILESYSTEM,
            ) from exc

    if venv_dir.exists():
        if venv_is_usable(python):
            log.info("Virtual environment exists, reusing it: .venv")
            return python
        raise SetupError(
            ".venv exists but is broken or incomplete (often after Python is "
            "upgraded or moved). Re-run with --recreate-venv to rebuild it: "
            "py scripts\\setup.py --recreate-venv",
            EXIT_ENVIRONMENT,
        )

    log.info("Creating virtual environment: .venv")
    run_command([sys.executable, "-m", "venv", str(venv_dir)], cwd=root,
                failure="Could not create the virtual environment",
                exit_code=EXIT_ENVIRONMENT)
    if not venv_is_usable(python):
        raise SetupError(
            f"The virtual environment was created but {python} cannot run "
            f"pip. Delete .venv and try again.",
            EXIT_ENVIRONMENT,
        )
    log.info("Created virtual environment: .venv")
    return python


def file_sha256(path: Path) -> str:
    """Return the SHA-256 hash of a file's contents."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def install_dependencies(root: Path, python: Path) -> bool:
    """Install requirements.txt into .venv if it changed since last time.

    Returns True if pip was run, False if the install was skipped.
    """
    requirements = root / "requirements.txt"
    marker = root / REQUIREMENTS_MARKER
    try:
        digest = file_sha256(requirements)
        recorded = (marker.read_text(encoding="utf-8").strip()
                    if marker.is_file() else None)
    except OSError as exc:
        raise SetupError(
            f"Cannot read {exc.filename or requirements}: {exc}. Close any "
            f"program that has it open, then try again.",
            EXIT_FILESYSTEM,
        ) from exc
    if recorded == digest:
        log.info("Dependencies are up to date (requirements.txt unchanged), "
                 "skipping install")
        return False

    log.info("Installing dependencies from requirements.txt into .venv "
             "(this can take a minute)")
    # "python -m pip" uses the venv's own pip, so nothing is installed
    # globally.
    run_command(
        [python, "-m", "pip", "install", "--disable-pip-version-check",
         "-r", requirements],
        cwd=root,
        failure=("Dependency installation failed. Check your internet "
                 "connection and the package names in requirements.txt"),
        exit_code=EXIT_DEPENDENCIES,
    )
    # Written only after a successful install, so a failed install is
    # retried on the next run.
    marker.write_text(digest, encoding="utf-8")
    log.info("Dependencies installed")
    return True


# --------------------------------------------------------------------------
# Step 5: starting and stopping the application
# --------------------------------------------------------------------------

def port_in_use(host: str = APP_HOST, port: int = APP_PORT) -> bool:
    """Return True if something accepts connections on host:port."""
    try:
        with socket.create_connection((host, port), timeout=1):
            return True
    except OSError:
        return False


def app_is_healthy() -> bool:
    """Return True if GET /health answers 200 with {"status": "ok"}."""
    try:
        with urllib.request.urlopen(HEALTH_URL, timeout=2) as response:
            body = json.loads(response.read().decode("utf-8"))
            return response.status == 200 and body.get("status") == "ok"
    except (urllib.error.URLError, OSError, ValueError, AttributeError):
        return False


def startup_failure_reason(process: subprocess.Popen, timeout: int) -> str:
    """Describe why the app did not become healthy."""
    code = process.poll()
    if code is not None:
        return f"The app exited during startup with exit code {code}"
    return (f"The app did not pass its health check within {timeout} "
            f"seconds")


def wait_until_healthy(process: subprocess.Popen, timeout: int) -> bool:
    """Wait for the app to pass its health check.

    Returns False if the process exits or the timeout passes first.
    """
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            return False
        if app_is_healthy():
            return True
        time.sleep(0.5)
    return False


def kill_process_tree(pid: int) -> None:
    """Stop a process and its children.

    On Windows, .venv\\Scripts\\python.exe is a small launcher that starts
    the real Python as a child process, so the whole tree must be stopped
    or the app keeps running.
    """
    if IS_WINDOWS:
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],
                       capture_output=True, check=False)
        return
    try:
        os.killpg(pid, signal.SIGTERM)  # detached apps lead their own group
    except (ProcessLookupError, PermissionError):
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass


def is_python_process(pid: int) -> bool:
    """Return True if the process with this PID is a Python interpreter.

    Process IDs are reused by the operating system, so a stale PID file
    could point at an unrelated program; this check prevents stopping it.
    """
    if IS_WINDOWS:
        result = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
            capture_output=True, text=True, check=False,
        )
        return "python" in result.stdout.lower()
    result = subprocess.run(["ps", "-p", str(pid), "-o", "comm="],
                            capture_output=True, text=True, check=False)
    return "python" in result.stdout.lower()


def wait_until_port_free(timeout: int = 10) -> bool:
    """Wait for the app's port to close. Returns False on timeout."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not port_in_use():
            return True
        time.sleep(0.5)
    return False


def remove_pid_file(root: Path) -> None:
    """Delete the PID file if it exists."""
    try:
        (root / PID_FILE).unlink()
    except FileNotFoundError:
        pass


def app_command(python: Path) -> list:
    """Return the command that runs the app exactly as its README does."""
    return [str(python), "app.py"]


def app_environment() -> dict:
    """Return the environment for the app process.

    PYTHONUNBUFFERED makes the app's output appear in logs/app.log
    immediately instead of in delayed chunks.
    """
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    return env


def start_app(root: Path, python: Path, detach: bool, timeout: int) -> int:
    """Start app.py unless it is already running; return an exit code."""
    # The port check comes first because it is fast; the health check then
    # tells this app apart from an unrelated program using the same port.
    if port_in_use():
        if app_is_healthy():
            log.info("The app is already running at %s - not starting a "
                     "second copy", APP_URL)
            return EXIT_OK
        raise SetupError(
            f"Port {APP_PORT} is already used by another program, so the app "
            f"cannot start. Find it with: Get-NetTCPConnection -LocalPort "
            f"{APP_PORT} -State Listen | Select-Object OwningProcess - then "
            f"close that program and try again.",
            EXIT_PORT_IN_USE,
        )
    if detach:
        return start_detached(root, python, timeout)
    return run_foreground(root, python, timeout)


def start_detached(root: Path, python: Path, timeout: int) -> int:
    """Start the app in the background, logging to logs/app.log."""
    if IS_WINDOWS:
        options = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP
                   | subprocess.DETACHED_PROCESS}
    else:
        options = {"start_new_session": True}

    log.info("Starting the app in the background (output: %s)",
             APP_LOG.as_posix())
    try:
        with open(root / APP_LOG, "a", encoding="utf-8") as app_log:
            process = subprocess.Popen(
                app_command(python), cwd=root, env=app_environment(),
                stdin=subprocess.DEVNULL, stdout=app_log,
                stderr=subprocess.STDOUT, **options,
            )
    except OSError as exc:
        raise SetupError(f"Could not start the app: {exc}",
                         EXIT_STARTUP) from exc
    (root / PID_FILE).write_text(str(process.pid), encoding="utf-8")

    if not wait_until_healthy(process, timeout):
        reason = startup_failure_reason(process, timeout)
        kill_process_tree(process.pid)
        remove_pid_file(root)
        raise SetupError(f"{reason}. See {root / APP_LOG} for its error "
                         f"output.", EXIT_STARTUP)
    log.info("The app is running at %s (health check: %s)",
             APP_URL, HEALTH_URL)
    log.info("Stop it with: py scripts\\setup.py --stop")
    return EXIT_OK


def run_foreground(root: Path, python: Path, timeout: int) -> int:
    """Run the app in this window until it exits or Ctrl+C is pressed."""
    log.info("Starting the app (press Ctrl+C to stop it)")
    try:
        process = subprocess.Popen(app_command(python), cwd=root,
                                   env=app_environment())
    except OSError as exc:
        raise SetupError(f"Could not start the app: {exc}",
                         EXIT_STARTUP) from exc
    (root / PID_FILE).write_text(str(process.pid), encoding="utf-8")

    try:
        if not wait_until_healthy(process, timeout):
            reason = startup_failure_reason(process, timeout)
            kill_process_tree(process.pid)
            raise SetupError(f"{reason}. See the error output above.",
                             EXIT_STARTUP)
        log.info("The app is running at %s (health check: %s)",
                 APP_URL, HEALTH_URL)
        log.info("Press Ctrl+C to stop it")
        code = process.wait()
    except KeyboardInterrupt:
        # Ctrl+C reaches the app too, since it shares this console. Give it
        # time to exit cleanly, then make sure it is gone.
        log.info("Stopping the app")
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            kill_process_tree(process.pid)
        log.info("The app has stopped")
        return EXIT_OK
    finally:
        remove_pid_file(root)

    if code != 0:
        raise SetupError(f"The app stopped with exit code {code} (it "
                         f"crashed or was stopped from outside this "
                         f"window).", EXIT_STARTUP)
    log.info("The app has stopped")
    return EXIT_OK


def stop_app(root: Path) -> int:
    """Stop the app started by this script, using logs/app.pid."""
    pid_file = root / PID_FILE
    if not pid_file.is_file():
        if port_in_use():
            raise SetupError(
                f"Something is running on port {APP_PORT}, but it was not "
                f"started by this script (no {PID_FILE.as_posix()}). Stop it "
                f"in the window where it runs with Ctrl+C.",
                EXIT_STARTUP,
            )
        log.info("The app is not running; nothing to stop")
        return EXIT_OK

    try:
        pid = int(pid_file.read_text(encoding="utf-8").strip())
    except ValueError:
        log.warning("Ignoring unreadable PID file %s", PID_FILE.as_posix())
        remove_pid_file(root)
        return stop_app(root)
    except OSError as exc:
        raise SetupError(
            f"Cannot read {pid_file}: {exc}. Close any program that has it "
            f"open, then try again.",
            EXIT_FILESYSTEM,
        ) from exc

    if not port_in_use():
        # The app already exited (e.g. the computer restarted).
        log.info("The app is not running; removing old PID file")
        remove_pid_file(root)
        return EXIT_OK

    if not is_python_process(pid):
        remove_pid_file(root)
        raise SetupError(
            f"PID {pid} from {PID_FILE.as_posix()} is no longer the app, but "
            f"port {APP_PORT} is in use by another program. Not stopping "
            f"anything. Stop the app in the window where it runs with "
            f"Ctrl+C.",
            EXIT_STARTUP,
        )

    log.info("Stopping the app (PID %d)", pid)
    kill_process_tree(pid)
    if not wait_until_port_free():
        raise SetupError(
            f"Port {APP_PORT} is still in use after stopping PID {pid}. "
            f"The app may have been started another way; stop it in its own "
            f"window with Ctrl+C.",
            EXIT_STARTUP,
        )
    remove_pid_file(root)
    log.info("The app has stopped")
    return EXIT_OK


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------

def configure_logging() -> None:
    """Log to the console; a log file is added once logs/ exists."""
    logging.basicConfig(level=logging.INFO, stream=sys.stdout,
                        format="%(asctime)s %(levelname)-7s %(message)s",
                        datefmt="%H:%M:%S")


def add_file_logging(root: Path) -> None:
    """Also write log messages to logs/setup.log."""
    handler = logging.FileHandler(root / SETUP_LOG, encoding="utf-8")
    handler.setFormatter(logging.Formatter(
        "%(asctime)s %(levelname)-7s %(message)s"))
    logging.getLogger().addHandler(handler)


def parse_args(argv: Optional[Sequence[str]]) -> argparse.Namespace:
    """Parse command-line options."""
    parser = argparse.ArgumentParser(
        description="Set up and start the Selera Corner Flask app.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--detach", action="store_true",
                      help="run the app in the background")
    mode.add_argument("--no-start", action="store_true",
                      help="set up only; do not start the app")
    mode.add_argument("--stop", action="store_true",
                      help="stop the app started by this script")
    parser.add_argument("--recreate-venv", action="store_true",
                        help="delete and rebuild .venv")
    parser.add_argument("--project-dir", type=Path, default=PROJECT_ROOT,
                        help="project folder (default: the folder above "
                             "scripts/); useful for testing on a copy")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run the setup steps and return the process exit code."""
    args = parse_args(argv)
    configure_logging()
    root = args.project_dir.resolve()

    try:
        if args.stop:
            return stop_app(root)

        log.info("Setting up the project in %s", root)
        log.info("[1/5] Validating the environment")
        check_python_version()
        check_prerequisites()
        check_project_files(root)

        log.info("[2/5] Preparing directories and configuration")
        ensure_directories(root)
        add_file_logging(root)
        settings = load_settings(ensure_config(root))
        logging.getLogger().setLevel(settings.log_level)

        log.info("[3/5] Preparing the virtual environment")
        python = ensure_virtualenv(root, recreate=args.recreate_venv)

        log.info("[4/5] Installing dependencies")
        install_dependencies(root, python)

        if args.no_start:
            log.info("[5/5] Setup complete; not starting the app "
                     "(--no-start). Start it with: py scripts\\setup.py")
            return EXIT_OK
        log.info("[5/5] Starting the app")
        return start_app(root, python, detach=args.detach,
                         timeout=settings.startup_timeout)
    except SetupError as exc:
        log.error("%s", exc)
        return exc.exit_code
    except KeyboardInterrupt:
        log.error("Interrupted")
        return EXIT_INTERRUPTED
    except Exception:  # noqa: BLE001 - report anything unforeseen clearly
        log.exception("Unexpected error; please report the details above")
        return EXIT_UNEXPECTED


if __name__ == "__main__":
    sys.exit(main())
