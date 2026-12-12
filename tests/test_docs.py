"""Tests for the project documentation.

These keep the written deliverables consistent as the project changes:
- the IaC theory explanation stays within the required 500-800 words;
- links between the README files point to files that exist.
"""

import re

import pytest

from conftest import PROJECT_ROOT

THEORY = PROJECT_ROOT / "IAC_THEORY.md"
READMES = sorted(PROJECT_ROOT.glob("README*.md"))

# Markdown links to local files, e.g. [setup guide](README_MEMBER1.md)
LOCAL_LINK = re.compile(r"\]\((?!https?://|#)([^)#\s]+)")


def body_word_count(text):
    """Count words, leaving out Markdown headings (lines starting with #)."""
    lines = [line for line in text.splitlines()
             if not line.lstrip().startswith("#")]
    return len(" ".join(lines).split())


def test_word_count_ignores_headings():
    assert body_word_count("# A heading\nthree body words\n## Another") == 3


@pytest.mark.skipif(not THEORY.exists(),
                    reason="IAC_THEORY.md is not in this copy of the project")
def test_theory_explanation_is_500_to_800_words():
    words = body_word_count(THEORY.read_text(encoding="utf-8"))
    assert 500 <= words <= 800, f"IAC_THEORY.md has {words} words"


@pytest.mark.skipif(not THEORY.exists(),
                    reason="IAC_THEORY.md is not in this copy of the project")
@pytest.mark.parametrize("principle", [
    "Automation", "Repeatability", "Idempotency", "Version control",
    "Reduced manual configuration",
])
def test_theory_covers_each_iac_principle(principle):
    assert principle in THEORY.read_text(encoding="utf-8")


def test_readme_files_exist():
    names = [path.name for path in READMES]
    for expected in ("README.md", "README_MEMBER1.md", "README_MEMBER3.md"):
        assert expected in names


@pytest.mark.parametrize("readme", READMES, ids=lambda path: path.name)
def test_readme_links_point_to_existing_files(readme):
    text = readme.read_text(encoding="utf-8")
    missing = [target for target in LOCAL_LINK.findall(text)
               if not (PROJECT_ROOT / target).exists()]
    assert not missing, f"{readme.name} links to missing files: {missing}"
