"""Unit tests for scripts/setup.py (the IaC setup script).

These run on temporary folders and replace slow or external steps (pip,
network ports) with stand-ins, so they are fast and never touch the real
project, .venv or port 5000.
"""

import pytest


# ---- Environment validation ------------------------------------------------

def test_python_38_is_rejected(iac_setup):
    with pytest.raises(iac_setup.SetupError) as error:
        iac_setup.check_python_version((3, 8, 18))
    assert error.value.exit_code == iac_setup.EXIT_ENVIRONMENT
    assert "3.9" in str(error.value)


@pytest.mark.parametrize("version", [(3, 9, 0), (3, 12, 10)])
def test_supported_python_is_accepted(iac_setup, version):
    iac_setup.check_python_version(version)


def test_complete_project_passes(iac_setup, project):
    iac_setup.check_project_files(project)


@pytest.mark.parametrize("missing", ["app.py", "requirements.txt",
                                     "templates/index.html"])
def test_missing_file_is_reported(iac_setup, project, missing):
    (project / missing).unlink()
    with pytest.raises(iac_setup.SetupError) as error:
        iac_setup.check_project_files(project)
    assert error.value.exit_code == iac_setup.EXIT_ENVIRONMENT
    assert missing in str(error.value)


def test_missing_static_dir_is_reported(iac_setup, project):
    (project / "static").rmdir()
    with pytest.raises(iac_setup.SetupError) as error:
        iac_setup.check_project_files(project)
    assert "static/" in str(error.value)


# ---- Directories and configuration (idempotency) ---------------------------

def test_directories_are_created_once(iac_setup, project):
    iac_setup.ensure_directories(project)
    marker = project / "logs" / "keep.txt"
    marker.write_text("existing data", encoding="utf-8")

    iac_setup.ensure_directories(project)  # second run

    assert (project / "config").is_dir()
    assert marker.read_text(encoding="utf-8") == "existing data"


def test_logs_as_file_is_an_error(iac_setup, project):
    (project / "logs").write_text("not a folder", encoding="utf-8")
    with pytest.raises(iac_setup.SetupError) as error:
        iac_setup.ensure_directories(project)
    assert error.value.exit_code == iac_setup.EXIT_FILESYSTEM


def test_config_files_are_created(iac_setup, project):
    iac_setup.ensure_directories(project)
    config = iac_setup.ensure_config(project)
    assert config.is_file()
    assert (project / "config" / "app.env.example").is_file()
    assert "STARTUP_TIMEOUT_SECONDS=20" in config.read_text(encoding="utf-8")


def test_existing_config_is_never_overwritten(iac_setup, project):
    iac_setup.ensure_directories(project)
    config = iac_setup.ensure_config(project)
    config.write_text("STARTUP_TIMEOUT_SECONDS=45\n", encoding="utf-8")

    iac_setup.ensure_config(project)
    iac_setup.ensure_config(project)

    expected = "STARTUP_TIMEOUT_SECONDS=45\n"
    assert config.read_text(encoding="utf-8") == expected


def test_settings_are_read_from_config(iac_setup, tmp_path):
    config = tmp_path / "app.env"
    config.write_text("# comment\nSTARTUP_TIMEOUT_SECONDS=45\n"
                      "LOG_LEVEL=debug\n", encoding="utf-8")
    settings = iac_setup.load_settings(config)
    assert settings.startup_timeout == 45
    assert settings.log_level == "DEBUG"


@pytest.mark.parametrize("value", ["abc", "0", "-5", ""])
def test_invalid_timeout_is_rejected(iac_setup, tmp_path, value):
    config = tmp_path / "app.env"
    config.write_text(f"STARTUP_TIMEOUT_SECONDS={value}\n", encoding="utf-8")
    with pytest.raises(iac_setup.SetupError) as error:
        iac_setup.load_settings(config)
    assert error.value.exit_code == iac_setup.EXIT_ENVIRONMENT


def test_unknown_log_level_falls_back_to_info(iac_setup, tmp_path):
    config = tmp_path / "app.env"
    config.write_text("LOG_LEVEL=LOUD\n", encoding="utf-8")
    assert iac_setup.load_settings(config).log_level == "INFO"


# ---- Dependency installation -----------------------------------------------

@pytest.fixture
def pip_calls(iac_setup, monkeypatch):
    """Record pip commands instead of running them."""
    calls = []
    monkeypatch.setattr(iac_setup, "run_command",
                        lambda command, **kwargs: calls.append(command))
    return calls


def test_dependencies_install_only_when_requirements_change(
        iac_setup, project, pip_calls):
    (project / ".venv").mkdir()
    python = iac_setup.venv_python(project)

    assert iac_setup.install_dependencies(project, python) is True
    assert iac_setup.install_dependencies(project, python) is False
    assert len(pip_calls) == 1

    (project / "requirements.txt").write_text("Flask>=3.1,<4.0\n",
                                              encoding="utf-8")
    assert iac_setup.install_dependencies(project, python) is True
    assert len(pip_calls) == 2


def test_failed_install_is_retried_next_time(iac_setup, project, monkeypatch):
    (project / ".venv").mkdir()

    def failing_pip(command, **kwargs):
        raise iac_setup.SetupError("pip failed", iac_setup.EXIT_DEPENDENCIES)

    monkeypatch.setattr(iac_setup, "run_command", failing_pip)
    with pytest.raises(iac_setup.SetupError) as error:
        iac_setup.install_dependencies(project,
                                       iac_setup.venv_python(project))
    assert error.value.exit_code == iac_setup.EXIT_DEPENDENCIES
    assert not (project / iac_setup.REQUIREMENTS_MARKER).exists()


def test_unreadable_requirements_is_a_clear_error(iac_setup, project,
                                                  monkeypatch, pip_calls):
    (project / ".venv").mkdir()

    def locked(path):
        raise PermissionError(13, "Permission denied", str(path))

    monkeypatch.setattr(iac_setup, "file_sha256", locked)
    with pytest.raises(iac_setup.SetupError) as error:
        iac_setup.install_dependencies(project,
                                       iac_setup.venv_python(project))
    assert error.value.exit_code == iac_setup.EXIT_FILESYSTEM
    assert "requirements.txt" in str(error.value)
    assert not pip_calls


def test_pip_runs_inside_the_venv(iac_setup, project, pip_calls):
    (project / ".venv").mkdir()
    python = iac_setup.venv_python(project)
    iac_setup.install_dependencies(project, python)
    command = pip_calls[0]
    assert command[0] == python
    assert ".venv" in str(command[0])
    assert command[1:4] == ["-m", "pip", "install"]


# ---- Starting and stopping the app -----------------------------------------

def test_running_app_is_not_started_twice(iac_setup, project, monkeypatch):
    monkeypatch.setattr(iac_setup, "port_in_use", lambda: True)
    monkeypatch.setattr(iac_setup, "app_is_healthy", lambda: True)

    def must_not_start(*args, **kwargs):
        raise AssertionError("a second copy of the app was started")

    monkeypatch.setattr(iac_setup, "start_detached", must_not_start)
    monkeypatch.setattr(iac_setup, "run_foreground", must_not_start)

    result = iac_setup.start_app(project, iac_setup.venv_python(project),
                                 detach=True, timeout=5)
    assert result == iac_setup.EXIT_OK


def test_port_used_by_another_program_is_an_error(iac_setup, project,
                                                  monkeypatch):
    monkeypatch.setattr(iac_setup, "port_in_use", lambda: True)
    monkeypatch.setattr(iac_setup, "app_is_healthy", lambda: False)
    with pytest.raises(iac_setup.SetupError) as error:
        iac_setup.start_app(project, iac_setup.venv_python(project),
                            detach=True, timeout=5)
    assert error.value.exit_code == iac_setup.EXIT_PORT_IN_USE


def test_stop_when_not_running_succeeds(iac_setup, project, monkeypatch):
    monkeypatch.setattr(iac_setup, "port_in_use", lambda: False)
    assert iac_setup.stop_app(project) == iac_setup.EXIT_OK


def test_stop_removes_stale_pid_file(iac_setup, project, monkeypatch):
    (project / "logs").mkdir()
    pid_file = project / iac_setup.PID_FILE
    pid_file.write_text("12345", encoding="utf-8")
    monkeypatch.setattr(iac_setup, "port_in_use", lambda: False)

    assert iac_setup.stop_app(project) == iac_setup.EXIT_OK
    assert not pid_file.exists()


def test_unreadable_pid_file_is_a_clear_error(iac_setup, project,
                                              monkeypatch):
    (project / "logs").mkdir()
    pid_file = project / iac_setup.PID_FILE
    pid_file.write_text("12345", encoding="utf-8")

    def locked(self, *args, **kwargs):
        raise PermissionError(13, "Permission denied", str(self))

    monkeypatch.setattr(type(pid_file), "read_text", locked)
    with pytest.raises(iac_setup.SetupError) as error:
        iac_setup.stop_app(project)
    assert error.value.exit_code == iac_setup.EXIT_FILESYSTEM


def test_stop_never_kills_an_unrelated_process(iac_setup, project,
                                               monkeypatch):
    (project / "logs").mkdir()
    (project / iac_setup.PID_FILE).write_text("12345", encoding="utf-8")
    monkeypatch.setattr(iac_setup, "port_in_use", lambda: True)
    monkeypatch.setattr(iac_setup, "is_python_process", lambda pid: False)

    def must_not_kill(pid):
        raise AssertionError(f"process {pid} was killed")

    monkeypatch.setattr(iac_setup, "kill_process_tree", must_not_kill)
    with pytest.raises(iac_setup.SetupError) as error:
        iac_setup.stop_app(project)
    assert error.value.exit_code == iac_setup.EXIT_STARTUP


# ---- Command line ----------------------------------------------------------

def test_main_returns_exit_code_for_missing_project(iac_setup, tmp_path):
    assert iac_setup.main(["--project-dir", str(tmp_path),
                           "--no-start"]) == iac_setup.EXIT_ENVIRONMENT


def test_conflicting_options_are_rejected(iac_setup):
    with pytest.raises(SystemExit) as error:
        iac_setup.parse_args(["--stop", "--detach"])
    assert error.value.code == 2
