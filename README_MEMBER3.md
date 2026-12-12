# Member 3 — Testing and Validation

This document describes the automated tests for the Selera Corner app
(`app.py`), the IaC setup script (`scripts/setup.py`) and the project
documentation, how to run them, and their results.

## 1. What is tested

The tests check the integration requirements in `README.md`:

- `GET /` returns HTTP 200 and shows the menu.
- `GET /health` returns HTTP 200 and `{"status":"ok"}`.

They also check that the setup script is functional, idempotent and handles
errors correctly, and that the documentation stays consistent.

## 2. Test strategy

The tests are split into four groups, from fastest to most realistic:

| Layer | File | What it checks | Speed |
|-------|------|----------------|-------|
| Documentation tests | `tests/test_docs.py` | The IaC theory explanation is 500–800 words and covers each IaC principle; links between README files point to files that exist. | < 1 s |
| App tests | `tests/test_app.py` | Every page and endpoint of the Flask app, using Flask's built-in test client. No server is started. | < 1 s |
| Setup script unit tests | `tests/test_setup_script.py` | Each function of `setup.py` on temporary folders. pip and network checks are replaced with stand-ins, so the tests never touch the real `.venv` or port 5000. | < 1 s |
| End-to-end tests | `tests/test_integration.py` | Runs the real `setup.py --detach`, calls the app over HTTP, runs the script again, then stops it. | ~15 s |

The end-to-end tests start a real server on port 5000, so they only run when
asked for with `-m integration`.

## 3. Running the tests (Windows PowerShell)

From the project folder:

```powershell
cd C:\Users\admin\Desktop\restaurant-menu-iac

# 1. Set up the project (creates .venv and installs Flask)
py scripts\setup.py --no-start

# 2. Install the test tool (pytest) into .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt

# 3. Run the fast tests (app + setup script)
.\.venv\Scripts\python.exe -m pytest -v

# 4. Run the end-to-end tests (port 5000 must be free)
.\.venv\Scripts\python.exe -m pytest -m integration -v
```

`requirements-dev.txt` lists the test tools separately, so `requirements.txt`
still contains only what the app needs to run.

## 4. Test list

### App tests (`tests/test_app.py`)

| Test | Requirement checked |
|------|---------------------|
| `test_home_returns_200_html` | `GET /` returns 200 with an HTML page |
| `test_home_shows_restaurant_name` | The page shows "Selera Corner" |
| `test_home_shows_every_category` | Each menu category appears (one test per category) |
| `test_home_shows_every_item_with_price` | Each item appears with its price as `RM 0.00` (one test per item) |
| `test_home_links_stylesheet`, `test_stylesheet_is_served` | The CSS file is linked and served |
| `test_health_returns_200_ok` | `GET /health` returns 200 and exactly `{"status": "ok"}` |
| `test_unknown_page_returns_404` | Unknown pages return 404 |
| `test_post_is_not_allowed` | `POST` to `/` and `/health` returns 405 |
| `test_menu_data_is_not_empty` | The menu has categories and items |

The category and item tests read the menu from `app.py`, so they still apply
when items are added or changed.

### Setup script unit tests (`tests/test_setup_script.py`)

| Area | What is checked |
|------|-----------------|
| Validation | Python 3.8 rejected; 3.9 and 3.12 accepted; each missing project file is reported with exit code 3 |
| Idempotency | Folders created once, existing files inside kept; `config/app.env` never overwritten after repeated runs |
| Configuration | Settings read correctly; invalid timeouts (`abc`, `0`, `-5`, empty) rejected; unknown log level falls back to INFO |
| Dependencies | pip runs only when `requirements.txt` changes; a failed install is retried next time; pip runs with the `.venv` Python, never the global one; an unreadable `requirements.txt` gives exit 4 with a clear message |
| Start/stop | A running app is not started twice; port used by another program gives exit 7; `--stop` with nothing running succeeds; stale PID files removed; an unreadable PID file gives exit 4; an unrelated process is never killed |
| Command line | Missing project gives exit 3; `--stop --detach` together is rejected |

### End-to-end tests (`tests/test_integration.py`)

| Test | What is checked |
|------|-----------------|
| `test_setup_starts_app_and_endpoints_respond` | `setup.py --detach` exits 0; `/` and `/health` respond over real HTTP |
| `test_second_run_changes_nothing` | A second run keeps the config, reuses `.venv`, skips installing, and does not start a second copy |
| `test_stop_frees_the_port` | `setup.py --stop` exits 0 and port 5000 is free afterwards |

### Documentation tests (`tests/test_docs.py`)

| Test | What is checked |
|------|-----------------|
| `test_theory_explanation_is_500_to_800_words` | `IAC_THEORY.md` has 500–800 words, not counting headings |
| `test_theory_covers_each_iac_principle` | It covers automation, repeatability, idempotency, version control and reduced manual configuration (one test per principle) |
| `test_readme_files_exist` | `README.md`, `README_MEMBER1.md` and `README_MEMBER3.md` exist |
| `test_readme_links_point_to_existing_files` | Every link to a local file in each `README*.md` points to a file that exists |
| `test_word_count_ignores_headings` | The word-count helper itself counts correctly |

The two `IAC_THEORY.md` tests are skipped, not failed, in a copy of the
project that does not contain that file.

## 5. Results

Run on Windows 11, Python 3.12.10, pytest 9.2.0:

| Command | Result |
|---------|--------|
| `python -m pytest -v` | **61 passed** in 1.41 s (3 end-to-end tests deselected) |
| `python -m pytest -m integration -v` | **3 passed** in 16.89 s; port 5000 free afterwards |

The same commands were also run on a fresh clone of the GitHub repository,
following only the documented steps, to confirm the project is reproducible.

**Checking that the tests catch real bugs:** on a throwaway copy of the
project, `/health` was changed to return `{"status": "down"}` and the price
format was changed from `RM 8.50` to `RM 8.5`. `tests/test_app.py` then
reported **8 failed, 11 passed**: the health test failed, and all 7 price
tests failed. The real `app.py` was not changed.

The documentation tests were checked the same way: a link to a missing file
was detected, and a 900-word text would fail the word-count test.

## 6. Limitations

- The tests check the HTML text, not how the page looks in a browser.
- Ctrl+C in the setup script's foreground mode is not tested automatically,
  because a keypress cannot be sent to another console window. See
  `README_MEMBER1.md` for the manual check.
- The end-to-end tests need port 5000 free. If it is in use, they are
  skipped with a message instead of failing.
- The tests were run on Windows only.
- There is no CI pipeline (for example GitHub Actions) yet, so the tests are
  run by hand.
