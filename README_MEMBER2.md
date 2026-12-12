# Member 2 — Flask Restaurant Menu Application

This document describes the Selera Corner Flask application, its design, dependencies, local validation and integration with the Python Infrastructure as Code (IaC) setup script. Member 2 is responsible for the target application that Member 1 provisions, Member 3 tests and Member 4 documents at project level.

## 1. Purpose

Selera Corner is a small restaurant menu website developed as the target application for the group's IaC assignment. Its purpose is to provide a functional, lightweight application that can be installed and started automatically without manual configuration of a database or external services.

The application displays Malaysian food and drinks, organised into categories with descriptions and prices in Malaysian Ringgit (RM). It also provides a health-check endpoint for deployment validation and automated testing.

## 2. Technologies and dependencies

| Technology | Purpose |
|---|---|
| Python | Application logic and execution |
| Flask | Web framework, HTTP routing and JSON responses |
| Jinja2 | Rendering menu data into an HTML template |
| HTML5 and CSS | Page structure and responsive styling |
| pip and venv | Dependency installation and environment isolation |
| Git and GitHub | Version control and team collaboration |

The application dependency is declared in `requirements.txt`:

```text
Flask>=3.0,<4.0
```

Flask installs its required supporting packages, including Jinja2 and Werkzeug, through pip. No database or separate JavaScript framework is required. Flask 3.1.3 was installed successfully during Member 2's local setup. The version range allows compatible Flask 3.x releases rather than guaranteeing identical package versions on every machine.

## 3. Application files

```text
restaurant-menu-iac/
├── app.py                  # Flask routes and menu data
├── requirements.txt        # Runtime dependencies
├── templates/
│   └── index.html          # Jinja2 menu template
├── static/
│   └── style.css           # Page styling
├── .gitignore              # Excludes generated/local files
└── README.md               # Project documentation
```

This tree shows the original application contribution, not the complete integrated repository. The IaC script, configuration and automated tests are described in the other members' documentation.

## 4. Application design and functionality

### Menu data

The `MENU` variable in `app.py` stores a list of categories. Each category contains a list of menu items with `name`, `description` and `price` fields. The original menu contains seven items:

| Category | Item | Price |
|---|---|---:|
| Main Course | Nasi Lemak | RM 8.50 |
| Main Course | Chicken Rice | RM 9.00 |
| Main Course | Fried Noodles | RM 7.50 |
| Drinks | Teh Tarik | RM 3.50 |
| Drinks | Iced Lemon Tea | RM 4.00 |
| Desserts | Cendol | RM 5.50 |
| Desserts | Ice Cream | RM 4.50 |

Keeping menu data in Python avoids database provisioning and makes the application easy to deploy. The HTML template loops through the categories and items, displaying prices to two decimal places. Menu content can be updated in `app.py` without redesigning the page.

### Application architecture

```text
Web browser / automated test
             |
             v
     Flask application (app.py)
        |                 |
      GET /           GET /health
        |                 |
     MENU data        JSON response
        |
  templates/index.html
        |
  HTML + static/style.css
```

The home route renders the menu using `render_template("index.html", menu=MENU)`. The stylesheet is served through Flask's static-file mechanism. The health route returns a JSON response without rendering a template.

### Routes and configuration

| Route | Method | Expected response |
|---|---|---|
| `/` | GET | HTTP 200; restaurant menu HTML |
| `/health` | GET | HTTP 200; `{"status":"ok"}` |
| `/static/style.css` | GET | HTTP 200; stylesheet |

The application starts on `127.0.0.1:5000` with debug mode disabled. The host and port are fixed in `app.py` and must remain consistent with Member 1's setup script.

## 5. Running the application

### Prerequisites

- Windows 10/11 with PowerShell (the team's primary tested platform).
- Python 3.9 or later, following the project prerequisites; Python 3.12 is the version documented for earlier team integration testing; Python 3.15.0 was also successfully tested by Member 2.
- Git for Windows, with Git available in PowerShell, to clone the repository.
- Internet access for initial dependency installation.
- Port 5000 available.

### Manual setup (Windows PowerShell)

Clone the shared repository if it is not already available locally:

```powershell
git clone https://github.com/hwangjet/restaurant-menu-iac.git  # Download the shared repository
cd restaurant-menu-iac  # Enter the project directory
```

Alternatively, open PowerShell in an existing project folder. Run:

```powershell
py -m venv .venv  # Create an isolated Python environment
.\.venv\Scripts\python.exe -m pip install -r requirements.txt  # Install Flask and runtime dependencies
.\.venv\Scripts\python.exe app.py  # Start the Flask application manually (Ctrl+C stops it)
```

Open <http://127.0.0.1:5000/> to view the menu and <http://127.0.0.1:5000/health> to check the application status. Press Ctrl+C in PowerShell to stop the manually started server.

### Automated setup

For the integrated group project, use Member 1's script from the project root instead of the manual setup:

```powershell
py scripts\setup.py  # Prepare the environment and start the app (Ctrl+C stops it)
```

For background execution and shutdown, use the following commands as separate actions. Stop any foreground instance before starting background mode:

```powershell
py scripts\setup.py --detach  # Start the app in the background
py scripts\setup.py --stop  # Stop the app started in background mode
```

Stop any manually started instance before testing automated startup. See [README_MEMBER1.md](README_MEMBER1.md) for the setup script's options and validation procedures.

## 6. Integration with Infrastructure as Code

The application provides a stable entry point (`app.py`), a dependency declaration (`requirements.txt`) and a health endpoint. These allow Member 1's automation to create or reuse the virtual environment, install dependencies and start the application without manual point-and-click steps.

The setup script polls `/health` to confirm startup and uses the endpoint as part of its duplicate-start detection. Its configuration, logging, idempotency and error handling are Member 1's responsibilities. The Flask application itself does not read `config/app.env`.

The application supports the project's IaC goals by keeping runtime requirements in version-controlled files, avoiding unnecessary infrastructure dependencies and providing a consistent startup command. Exact dependency reproducibility is limited by the version range in `requirements.txt`.

## 7. Testing and validation

Member 2 performed local validation on Windows using PowerShell and a web browser on 18 October 2026.

| Check | Observed result |
|---|---|
| Virtual environment creation | Successful |
| Dependency installation | Flask 3.1.3 and supporting packages installed |
| Application startup | Server running on `127.0.0.1:5000` |
| Menu page | Displayed successfully after the template correction |
| Health endpoint | Browser displayed JSON with `status: ok` |
| Git staging and commit | Six project files committed; working tree clean |
| GitHub push | Successful; local `main` tracks `origin/main` |

The health endpoint can also be checked while the server is running:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/health  # Check the application health response
```

Expected JSON response:

```json
{"status":"ok"}
```

Member 3's documentation reports 61 fast tests and three end-to-end tests passed on Windows 11 with Python 3.12.10. These were the earlier team-reported results. Member 2 subsequently ran the updated suite independently on 26 November 2026; see Section 11 for the latest results. The app tests cover menu content, prices, stylesheet delivery, health responses and invalid requests. See [README_MEMBER3.md](README_MEMBER3.md) for the test commands and results.

## 8. Troubleshooting and error resolution

### Jinja2 template rendering error

During initial local testing, Flask started successfully but the menu page failed when rendering `templates/index.html` at line 28. The original loop used:

```jinja2
{% for item in group.items %}
```

Because `group` is a Python dictionary, attribute-style access can resolve `items` to the dictionary's built-in method instead of the list stored under the `items` key. The loop was corrected to use explicit key access:

```jinja2
{% for item in group["items"] %}
```

After restarting Flask, the restaurant menu displayed successfully. The corrected template was included in the initial Git commit.

| Problem | Resolution |
|---|---|
| `py` is not recognised | Install/configure Python and reopen PowerShell |
| Flask is missing | Install dependencies using the virtual environment's Python and `requirements.txt` |
| Menu page fails to render | Check the traceback and ensure the corrected Jinja2 template is used |
| Port 5000 is already in use | Stop the existing server before starting another instance |
| `git` is not recognised | Install Git for Windows with command-line PATH support and reopen PowerShell |

## 9. Git and GitHub contribution

Repository: <https://github.com/hwangjet/restaurant-menu-iac>

Member 2 created the initial local Git repository, staged the application files, committed the working application and pushed it to the shared GitHub repository.

| Detail | Recorded value |
|---|---|
| Git author name | `hwangjet` |
| Initial commit | `d5e0629` |
| Commit message | `Add Flask restaurant menu application` |
| Branch | `main` |
| Initial commit contents | Six files, 145 insertions |

The original `.gitignore` excludes `.venv/`, `__pycache__/`, `*.py[cod]`, `.env` and `.pytest_cache/`. This keeps generated Python files and local environment data out of the initial application commit. Member 1 documents additional exclusions for generated configuration and logs in the integrated project.

The repository was shared with group members for their respective contributions. Each member should commit their own work under their own Git identity to maintain a traceable collaboration history. See [README_MEMBER4.md](README_MEMBER4.md) for project-level documentation and collaboration guidance.

## 10. Limitations and future improvements

- The menu is stored in memory; there is no database, ordering, payment or authentication functionality. These are outside the minimal target application's scope.
- Flask's built-in development server is used for local coursework demonstration, not production hosting.
- The server is bound to localhost and is not directly accessible from other computers.
- The health endpoint confirms that the Flask process responds; it does not independently verify every menu item or stylesheet.
- Member 2's local validation was performed on Windows. Cross-platform operation was not independently verified.
- Future improvements could include configurable host/port settings, pinned dependencies and CI/CD integration, coordinated with the other members to preserve the setup and test interfaces.

The application and its version-controlled source files provide the target workload for the group's IaC assignment and subsequent CI/CD demonstration.


## 11. Final integration and independent validation

**Validation date:** 26 November 2026

Member 2 independently validated the integrated group project on Windows using PowerShell, Python 3.15.0, Flask 3.1.3 and pytest 9.2.0. The validation included automated deployment, sequential idempotency, a fresh GitHub clone and the complete automated test suite.

| Validation activity | Observed result |
|---|---|
| Automated setup using existing environment | Passed; all five stages completed |
| Graceful shutdown using Ctrl+C | Passed |
| Sequential idempotency | Passed; configuration and virtual environment preserved, unchanged dependencies skipped |
| Fresh-clone deployment | Passed; configuration and virtual environment created automatically |
| Automatic dependency installation | Passed |
| Application startup and health check | HTTP 200 |
| Restaurant homepage and stylesheet | HTTP 200 |
| Standard automated tests | 62 passed in 0.88 seconds; 3 deselected |
| Complete automated test suite | 65 passed in 21.09 seconds; no failures |

### Reproducing the validation

Stop any existing application instance with Ctrl+C before starting a fresh deployment. Use a separate, unused test directory to avoid changing the original working project. Run each command separately in PowerShell:

```powershell
cd C:\  # Go to the C: drive
git clone https://github.com/hwangjet/restaurant-menu-iac.git restaurant-menu-test  # Clone into a separate, unused test folder
cd C:\restaurant-menu-test  # Enter the fresh test directory
py scripts\setup.py  # Automatically deploy and start the app
```

The fresh deployment completed in approximately 16 seconds, from environment validation to a successful health check. No manual virtual environment creation or runtime dependency installation was required. The browser also requested `/favicon.ico`, which returned HTTP 404 because no favicon was provided; the homepage and stylesheet loaded successfully.

Stop the application with Ctrl+C, then install the development dependencies and run the tests:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt  # Install development and testing dependencies
.\.venv\Scripts\python.exe -m pytest -v  # Run the default test suite
.\.venv\Scripts\python.exe -m pytest -v -o addopts=""  # Run all tests, including integration tests
```

The final command includes the three tests deselected by the default pytest configuration. All 65 tests passed, including application, documentation, setup-script and end-to-end integration tests.

### Git collaboration verification

The command `git shortlog -sn HEAD` reported 11 commits attributed to four authors at the time of validation, including two commits attributed to Member 2 (`hwangjet`). This confirms that all four author identities appear in the checked-out history; commit counts alone do not establish the quality or balance of contributions.

### Validation scope

These results demonstrate successful integration, repeatability and sequential idempotency on Member 2's Windows PC. Python and Git were already installed, so the fresh-clone test validates a clean project environment rather than a completely bare operating system. Cross-platform deployment and production readiness were not independently verified. The test results apply to the repository version tested on the validation date.
