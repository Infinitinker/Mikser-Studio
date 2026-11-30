"""Tests for check_terms.py, on small repositories built in a temporary folder, and on the real tree."""

import shutil
import subprocess
from pathlib import Path

import pytest

from tools import check_terms
from tools.check_terms import TermsError

TERMS = """\
# Terms

| Term | Meaning | Not |
|---|---|---|
| shortcut | The keys that run a command. | hotkey |

## Words the terms check refuses

| Not | Use |
|---|---|
| hotkey | shortcut |
| add-on, addon | plugin |
| MVP | first version |

## Later
"""


def repository(root: Path, files: dict[str, str], terms: str = TERMS) -> Path:
    """Writes the terms page and the files, given as path and text, and adds them to a new git repository."""
    for name, text in {"docs/terms.md": terms, **files}.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    git = shutil.which("git")
    assert git is not None
    subprocess.run([git, "init", "-q"], cwd=root, check=True)  # noqa: S603 - git with fixed arguments
    subprocess.run([git, "add", "-A"], cwd=root, check=True)  # noqa: S603 - git with fixed arguments
    return root


def found(root: Path) -> list[str]:
    """The problems as the check prints them."""
    return [str(problem) for problem in check_terms.problems(root)]


def test_the_real_tree_uses_no_refused_word() -> None:
    """The repository itself passes."""
    assert found(check_terms.REPOSITORY) == []


def test_the_table_is_read_with_each_word_of_a_cell() -> None:
    """Words are lowercased; a cell may list several."""
    assert check_terms.refused_words(TERMS) == {
        "hotkey": "shortcut",
        "add-on": "plugin",
        "addon": "plugin",
        "mvp": "first version",
    }


def test_a_refused_word_is_named_with_the_term_to_use(tmp_path: Path) -> None:
    """In any case, and with a plural s."""
    root = repository(tmp_path, {"README.md": "Set a Hotkey.\n\nTwo add-ons and the MVP.\n"})
    message = 'is a word the terms refuse: write "{}" (docs/terms.md)'
    assert found(root) == [
        f'README.md:1: "Hotkey" {message.format("shortcut")}',
        f'README.md:3: "add-ons" {message.format("plugin")}',
        f'README.md:3: "MVP" {message.format("first version")}',
    ]


def test_every_file_in_src_is_checked_and_other_code_is_not(tmp_path: Path) -> None:
    """src/ holds the interface's texts; the tools and tests do not."""
    root = repository(
        tmp_path,
        {
            "src/app/main.cpp": 'write("Press the hotkey.");\n',
            "src/ui/Menus.json": '{"label": "Addon"}\n',
            "tools/tool.py": "hotkey = 1\n",
            "tests/app/Tests.cpp": "// hotkey\n",
        },
    )
    assert [problem.split(": ", 1)[0] for problem in found(root)] == ["src/app/main.cpp:1", "src/ui/Menus.json:1"]


def test_a_longer_word_passes(tmp_path: Path) -> None:
    """Only whole words count."""
    root = repository(tmp_path, {"README.md": "hotkeyed, addonManager, MVPs2\n"})
    assert found(root) == []


def test_cells_under_a_not_column_pass(tmp_path: Path) -> None:
    """The terms page's own tables pass, and so does any other Not column; other cells do not."""
    root = repository(
        tmp_path, {"docs/rules.md": "| Write | Not |\n|---|---|\n| shortcut | hotkey |\n| hotkey | x |\n"}
    )
    assert [problem.split(": ", 1)[0] for problem in found(root)] == ["docs/rules.md:4"]


def test_a_marker_allows_the_word_it_names_on_its_line(tmp_path: Path) -> None:
    """Only that word, only on that line, and only with a reason: a marker without one is found too."""
    lines = [
        "The MVP button. <!-- terms-check: allow MVP (the name of a sports award) -->",
        "The MVP button. <!-- terms-check: allow hotkey (a quoted error) -->",
        "The MVP button. <!-- terms-check: allow MVP -->",
        "The MVP button.",
    ]
    root = repository(tmp_path, {"README.md": "\n".join(lines) + "\n"})
    assert [problem.split(": ", 1)[0] for problem in found(root)] == [
        "README.md:2",
        "README.md:3",
        "README.md:3",
        "README.md:4",
    ]


@pytest.mark.parametrize(
    ("terms", "message"),
    [
        ("# Terms\n", 'has no "Words the terms check refuses" section'),
        ("## Words the terms check refuses\n\nNone yet.\n", 'has no "| Not | Use |" table with rows'),
    ],
)
def test_a_terms_page_without_the_table_is_refused(tmp_path: Path, terms: str, message: str) -> None:
    """The check never runs without its list."""
    root = repository(tmp_path, {}, terms)
    with pytest.raises(TermsError, match=message.replace("|", r"\|")):
        check_terms.problems(root)
