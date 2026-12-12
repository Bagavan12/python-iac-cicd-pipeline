"""Shared pytest fixtures for the Selera Corner tests."""

import importlib.util
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Make app.py importable from the tests.
sys.path.insert(0, str(PROJECT_ROOT))


@pytest.fixture
def client():
    """A Flask test client that calls the app without starting a server."""
    from app import app

    app.config.update(TESTING=True)
    return app.test_client()


@pytest.fixture(scope="session")
def iac_setup():
    """The scripts/setup.py module, loaded under a name that cannot clash
    with other modules called "setup"."""
    path = PROJECT_ROOT / "scripts" / "setup.py"
    spec = importlib.util.spec_from_file_location("iac_setup", path)
    module = importlib.util.module_from_spec(spec)
    # Registered before loading because @dataclass looks the module up.
    sys.modules["iac_setup"] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def project(tmp_path):
    """A minimal copy of the project layout in a temporary folder."""
    (tmp_path / "app.py").write_text("# placeholder\n", encoding="utf-8")
    (tmp_path / "requirements.txt").write_text("Flask>=3.0,<4.0\n",
                                               encoding="utf-8")
    (tmp_path / "templates").mkdir()
    (tmp_path / "templates" / "index.html").write_text("<html></html>\n",
                                                       encoding="utf-8")
    (tmp_path / "static").mkdir()
    return tmp_path
