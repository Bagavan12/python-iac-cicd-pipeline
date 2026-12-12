# Selera Corner — Flask Restaurant Menu

## 1. Project Overview

Selera Corner is a Python Flask restaurant menu application developed for a group Infrastructure as Code (IaC) assignment.

The project combines a restaurant menu web application with a Python automation script that prepares the environment, installs dependencies, and starts the application. It demonstrates automation, repeatability, and collaboration using Git and GitHub.

## 2. Project Components

- **Restaurant Menu Application (Member 2):** The Flask web application, HTML templates, CSS, and application dependencies.
- **IaC Automation (Member 1):** The `scripts/setup.py` script for automated environment setup and application startup.
- **Testing (Member 3):** Testing the application endpoints and verifying expected responses.
- **Documentation and Git Collaboration (Member 4):** Maintaining project documentation, organising the repository, and reviewing setup instructions for reproducibility.

## 3. Technologies Used

- Python 3.9 or later (Python 3.11+ recommended)
- Flask
- pip
- Git and GitHub
- Infrastructure as Code (IaC) automation

## 4. Project Structure

```text
restaurant-menu-iac/
├── app.py
├── requirements.txt
├── templates/
│   └── index.html
├── static/
│   └── style.css
├── scripts/
│   └── setup.py
├── config/
│   ├── app.env.example
│   └── app.env
├── logs/
├── README.md
└── README_MEMBER1.md
└── README_MEMBER4.md
```

## 5. Prerequisites

Before running the application, ensure you have:

- Python 3.9 or later installed.
- The `py` launcher available on Windows.
- Internet access for installing dependencies on the first run.
- Port 5000 available.

## 6. Installation and Setup

### Automated Setup (Windows PowerShell)

1. Clone or download the repository.
2. Open PowerShell in the project root directory.
3. Run:

```powershell
py scripts\setup.py
```

The setup script prepares the environment, installs dependencies, and starts the application. Press `Ctrl+C` to stop the foreground application.

To prepare the environment without starting the application:

```powershell
py scripts\setup.py --no-start
```

For additional options, background execution, troubleshooting, and validation instructions, see [README_MEMBER1.md](README_MEMBER1.md).

### Manual Setup

Alternatively, run the application manually from the project root.

**Windows PowerShell:**

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

**Linux/macOS:**

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python app.py
```

The automated setup script's Linux/macOS support has not been tested. The manual commands above assume Python, pip, and the required dependencies are available.

## 7. Accessing the Application

Once the Flask server is running, open these URLs in a browser:

- **Restaurant menu:** http://127.0.0.1:5000/
- **Health check:** http://127.0.0.1:5000/health

The expected health-check response is:

```json
{
  "status": "ok"
}
```

The server should return HTTP 200 for both endpoints when operating correctly.

## 8. Testing and Validation

The following checks should be performed:

| Test | Expected result |
|---|---|
| Open the menu page (`GET /`) | HTTP 200 and the menu page is displayed |
| Open the health endpoint (`GET /health`) | HTTP 200 and a JSON status of `ok` |
| Run the setup script again | Existing resources are reused where appropriate |
| Change `requirements.txt` and rerun setup | Dependencies are reinstalled as needed |

Refer to `README_MEMBER1.md` for the detailed IaC validation procedures and reported test results.

## 9. Git Collaboration

Git and GitHub are used to manage source code and coordinate group contributions.

- Commit changes using the appropriate Git identity.
- Review changes before merging according to the group's workflow.
- Keep documentation updated when application features or setup procedures change.
- Exclude virtual environments, generated logs, caches, local configuration, and secrets from version control.
- Use the README and setup documentation to help other group members reproduce the project environment.

## 10. Limitations and Future Improvements

The automated setup script currently targets Windows as its primary tested environment. Linux/macOS automation support requires further testing.

Future improvements may include expanded application functionality, additional automated tests, and more comprehensive cross-platform support.

## 11. Additional Documentation

For detailed information about the IaC setup script, including its design decisions, error handling, configuration, command-line options, and validation procedures, see [README_MEMBER1.md](README_MEMBER1.md).