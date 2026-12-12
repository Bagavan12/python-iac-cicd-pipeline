# Member 1 — Python Infrastructure as Code (IaC) Setup

This document describes `scripts/setup.py`, the Python automation script that
prepares and starts the Selera Corner Flask application. The Flask
application itself (`app.py`, `templates/`, `static/`) is Member 2's work and
is not changed by this script.

## 1. Purpose

Setting up the app by hand takes several manual steps: create a virtual
environment, install dependencies, create folders and configuration, and
start the app. Each step can be forgotten or done differently on each
computer. `scripts/setup.py` defines all of these steps in code, so one
command produces the same working environment every time, on any machine
with Python.

## 2. Prerequisites

- Windows 10/11 with PowerShell (the script also has Linux/macOS code paths,
  but they have not been tested).
- Python 3.9 or later, installed from python.org or with
  `winget install Python.Python.3.12`. The `py` launcher is included.
- Internet access for the first run, to download Flask from PyPI.
- Port 5000 free. `app.py` always uses `127.0.0.1:5000`.

The script uses only the Python standard library, so nothing has to be
installed before running it.

## 3. Project structure

```
restaurant-menu-iac/
├── app.py                  # Flask app (Member 2)
├── requirements.txt        # Python dependencies (Member 2)
├── templates/index.html    # menu page template (Member 2)
├── static/style.css        # styles (Member 2)
├── scripts/
│   └── setup.py            # IaC setup script (Member 1)
├── config/
│   ├── app.env.example     # settings template, in Git (Member 1)
│   └── app.env             # local settings, created by setup.py, NOT in Git
├── logs/
│   ├── .gitkeep            # keeps the empty folder in Git
│   ├── setup.log           # setup.py log, NOT in Git
│   ├── app.log             # app output in --detach mode, NOT in Git
│   └── app.pid             # process ID of the running app, NOT in Git
├── .venv/                  # virtual environment, created by setup.py, NOT in Git
├── tests/                  # automated tests (see README_MEMBER3.md)
├── pytest.ini              # test settings
├── requirements-dev.txt    # test tools (pytest)
├── README.md
├── README_MEMBER1.md       # this file
├── README_MEMBER3.md       # testing
└── README_MEMBER4.md       # project overview and Git collaboration
```

## 4. Running the script (Windows PowerShell)

From the project folder:

```powershell
cd C:\Users\admin\Desktop\restaurant-menu-iac

py scripts\setup.py               # set up, then run the app in this window (Ctrl+C stops it)
py scripts\setup.py --detach      # set up, then run the app in the background
py scripts\setup.py --stop        # stop the app started with --detach
py scripts\setup.py --no-start    # set up only
py scripts\setup.py --recreate-venv   # rebuild a broken .venv, then continue
py scripts\setup.py --help        # list all options
```

When the app is running, open <http://127.0.0.1:5000/> for the menu, or
<http://127.0.0.1:5000/health> for the health check, which returns
`{"status":"ok"}`.

The script prints each step as it runs:

```
[1/5] Validating the environment
[2/5] Preparing directories and configuration
[3/5] Preparing the virtual environment
[4/5] Installing dependencies
[5/5] Starting the app
```

## 5. Dependencies and the virtual environment

- The script creates `.venv` in the project folder with `python -m venv`.
  The app's packages go into this folder only, never into the system Python,
  so other projects are not affected and the setup is reproducible.
- Dependencies come from the existing `requirements.txt`
  (`Flask>=3.0,<4.0`), which this script does not change. They are installed
  with `.venv\Scripts\python.exe -m pip install -r requirements.txt`.
- After a successful install, the script stores a SHA-256 hash of
  `requirements.txt` in `.venv\.requirements.sha256`. On later runs, if the
  hash is the same, the install is skipped. If `requirements.txt` changes,
  the dependencies are installed again. If an install fails, the hash is not
  saved, so the next run tries again.

## 6. Starting and stopping the app

The script runs `app.py` exactly as the main README does
(`.venv\Scripts\python.exe app.py`), with the project folder as the working
directory, so `templates/` and `static/` are found. It does not replace or
wrap the app.

After starting the app, the script polls `GET /health` until it returns
`{"status":"ok"}`. The wait time is `STARTUP_TIMEOUT_SECONDS` in
`config/app.env`, 20 seconds by default. If the app exits or does not become
healthy in time, the script stops it and exits with an error.

| Mode | How it runs | How to stop it |
|------|-------------|----------------|
| `py scripts\setup.py` | In the current window; app output is shown on screen | Ctrl+C |
| `py scripts\setup.py --detach` | In the background; output goes to `logs\app.log` | `py scripts\setup.py --stop` |

On Windows, `.venv\Scripts\python.exe` is a small launcher that starts the
real Python as a child process. `--stop` therefore stops the whole process
tree (`taskkill /T`); otherwise the app would keep running.

## 7. Design decisions

### Idempotency: running the script again is safe

Every step checks the current state before changing anything:

| Resource | First run | Later runs |
|----------|-----------|------------|
| `config/`, `logs/` | created | kept ("Directory exists, keeping it") |
| `config/app.env.example` | created only if missing | kept |
| `config/app.env` | copied from the example | **never overwritten**; your edits are kept |
| `.venv` | created | reused if it works |
| Dependencies | installed | skipped unless `requirements.txt` changed |
| The app | started | not started again if `/health` already answers |

A broken `.venv` is never deleted automatically. The script explains the
problem and asks you to run it with `--recreate-venv`.

### Error handling and exit codes

Expected problems are raised as a `SetupError`, which contains a clear message
and an exit code. `main()` catches it, logs the message, and returns that
code. Nothing is silently ignored. Unexpected errors are logged with a full
traceback and exit with code 1.

| Exit code | Meaning | Example |
|-----------|---------|---------|
| 0 | Success | Set up and running, or already running |
| 1 | Unexpected error | A bug; the traceback is shown |
| 2 | Invalid command-line options | `--stop --detach` together |
| 3 | Environment problem | Python too old, `app.py` missing, broken `.venv`, invalid config value |
| 4 | File-system problem | No write permission, `logs` is a file |
| 5 | Dependency install failed | No internet, unknown package |
| 6 | App failed to start or stop | App crashed, health check timed out |
| 7 | Port 5000 used by another program | Another server is already on port 5000 |

All messages are also written to `logs/setup.log`.

### Configuration and secrets

`app.py` has its host, port and debug settings written in its code and reads
no configuration. `config/app.env` therefore holds only settings for the
setup script: `STARTUP_TIMEOUT_SECONDS` and `LOG_LEVEL`. The example file is
committed to Git. The real `config/app.env`, the logs and `.venv` are listed
in `.gitignore`, so local settings and any future secrets are never
committed.

## 8. Known limitations and troubleshooting

- **Host and port are fixed** in `app.py` (`127.0.0.1:5000`), and the script
  mirrors them in `APP_HOST`/`APP_PORT`. If Member 2 changes the port in
  `app.py`, update those two constants too.
- **Duplicate detection uses the health check.** If any copy of this app is
  already answering on port 5000 (even one started from another folder), the
  script reports "already running" and does not start a second copy.
- **Dependencies are not re-checked when `requirements.txt` is unchanged.**
  If you uninstall packages from `.venv` by hand, run
  `py scripts\setup.py --recreate-venv`.
- **Linux/macOS code paths have not been tested.**
- The script needs Python 3.7 or later to even start (because of its
  syntax), and it reports a clear error for anything older than 3.9.

| Problem | Solution |
|---------|----------|
| `py` is not recognized | Install Python (see Prerequisites), then open a **new** PowerShell window |
| Exit code 7, port 5000 in use | `Get-NetTCPConnection -LocalPort 5000 -State Listen` shows the process; close it |
| Exit code 5, install failed | Check your internet connection and run again |
| Exit code 3, broken `.venv` | `py scripts\setup.py --recreate-venv` |
| `--stop` says it was not started by this script | The app was started another way; press Ctrl+C in its window |
| The app does not start | Read `logs\app.log` (in `--detach` mode) or the error on screen |

## 9. Validation commands

These commands check the script. Run them from the project folder.

```powershell
# Syntax check
py -m py_compile scripts\setup.py

# First run: creates config/, logs/, .venv, installs Flask
py scripts\setup.py --no-start

# Second run: everything is reused or skipped ("keeping", "reusing", "skipping")
py scripts\setup.py --no-start

# Start in the background and check the health endpoint
py scripts\setup.py --detach
Invoke-RestMethod http://127.0.0.1:5000/health

# Running it again does not start a second copy ("already running")
py scripts\setup.py --detach

# Stop it and confirm the port is free
py scripts\setup.py --stop
Get-NetTCPConnection -LocalPort 5000 -State Listen -ErrorAction SilentlyContinue

# Show the exit code of the last command
$LASTEXITCODE
```

### Test results

The script was tested on Windows 11 with Python 3.12.10. Error cases were
tested on throwaway copies of the project, so the real files were never at
risk.

| Test | Result |
|------|--------|
| `py_compile`, `pycodestyle` (PEP 8), `pyflakes` | No errors |
| Python 3.8 rejected, 3.9 accepted (version passed in to `check_python_version`) | Exit 3 for 3.8 |
| Missing `app.py` / missing `templates/` | Exit 3; nothing created |
| First run on a clean copy | Exit 0; `config/`, `logs/`, both config files, `.venv` created; Flask installed in `.venv` only |
| Second run | Exit 0; every resource reused or skipped; `.venv` timestamp unchanged |
| Edited `config/app.env`, then run again | Edits preserved (same SHA-256 hash) |
| `requirements.txt` changed | Dependencies installed again |
| `STARTUP_TIMEOUT_SECONDS=abc` | Exit 3 with a clear message |
| Non-existent package in `requirements.txt` | Exit 5; pip's error shown; next run retries |
| Broken `.venv` | Exit 3; not deleted; `--recreate-venv` rebuilt it (exit 0) |
| `logs` is a file | Exit 4 |
| `--stop --detach` together | Exit 2 (invalid options) |
| `--detach` | Exit 0; `/health` returns 200; app keeps running after the script ends |
| `--detach` again while running | Exit 0; "already running"; no second process |
| `--stop` | Exit 0; port 5000 free; no app processes left |
| `--stop` when not running / with a stale PID file | Exit 0; old PID file removed |
| Port 5000 used by another program | Exit 7; that program left running |
| `--stop` when the app was started another way | Exit 6; nothing stopped |
| App crashes on startup | Exit 6 ("exited during startup with exit code 1"); no processes left |
| Foreground mode | App started and passed its health check |
| Real project: `--detach`, again, `--stop` | Same results as above; `git status` shows only the intended files |

**Not tested automatically:** pressing Ctrl+C in foreground mode, because a
keypress cannot be sent to a separate console window from the test tools.
Test it by hand: run `py scripts\setup.py`, open the menu in a browser,
press Ctrl+C, and check that "The app has stopped" appears and that
<http://127.0.0.1:5000/> no longer loads.

## 10. How this demonstrates IaC principles

- **Automation:** One command replaces the manual steps of creating a venv,
  installing packages, creating folders and config, and starting the app.
- **Repeatability:** The same script and `requirements.txt` produce the same
  environment on every machine. Nothing depends on what someone remembered to
  do by hand.
- **Idempotency:** Running the script again only does work that is still
  needed (see the table in section 7). The final state is the same no matter
  how many times it runs.
- **Version control:** The script, the config template and the ignore rules
  are stored in Git with the application, so changes to the environment are
  tracked and reviewed like code. Generated or local files (`.venv`, logs,
  `config/app.env`) are excluded.
- **Reduced manual configuration:** The configuration file is created
  automatically with safe defaults, and checks such as the Python version,
  required files and port conflicts replace manual troubleshooting.
