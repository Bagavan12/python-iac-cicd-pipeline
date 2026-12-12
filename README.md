# Selera Corner — Minimal Flask Restaurant Menu

A small Python Flask application for the group's Infrastructure as Code (IaC) assignment.

## Prerequisites
- Python 3.9 or later (Python 3.11+ recommended)
- pip

## Run locally on Windows (PowerShell)
From the `restaurant-menu-iac` directory:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Visit http://127.0.0.1:5000/ for the menu and http://127.0.0.1:5000/health for the health check.
Press Ctrl+C to stop the server.

## Run locally on Linux/macOS

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python app.py
```

## Integration with Member 1
The IaC `setup.py` should provision Python/pip as needed, create/reuse a virtual environment, install dependencies from `requirements.txt`, create any required configuration, and launch `app.py` automatically. Running the setup a second time should not duplicate or break resources. This README describes local development only; the IaC script is a separate group deliverable.

**Automated setup:** run `py scripts\setup.py` from the project folder to set up and start the app in one step. See [README_MEMBER1.md](README_MEMBER1.md) for details.

## Integration with Member 3
- `GET /` should return HTTP 200 and show the menu.
- `GET /health` should return HTTP 200 and `{"status":"ok"}`.

**Automated tests:** run `.\.venv\Scripts\python.exe -m pytest -v` after setup. See [README_MEMBER3.md](README_MEMBER3.md) for details.

## Git collaboration
Commit application files under Member 2's own Git identity. Avoid committing `.venv`, caches, or secrets.
