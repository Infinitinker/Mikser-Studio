"""Tests for check_spelling.py, on small repositories built in a temporary folder, and on the real tree.

The spelling check reads this file too, so each British form here is quoted beside its American form.
"""

import shutil
import subprocess
from pathlib import Path

import pytest

from tools import check_spelling

COLOR = ("colour", "color")
CANCELED = ("cancelled", "canceled")


def repository(root: Path, files: dict[str, str | bytes]) -> Path:
    """Writes the files, each given as its path and its text or bytes, and adds them to a new git repository."""
    for name, content in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8", newline="\n")
    git = shutil.which("git")
    assert git is not None
    subprocess.run([git, "init", "-q"], cwd=root, check=True)  # noqa: S603 - git with fixed arguments
    subprocess.run([git, "add", "-A"], cwd=root, check=True)  # noqa: S603 - git with fixed arguments
    return root


def found(root: Path) -> list[str]:
    """The problems as the check prints them."""
    return [str(problem) for problem in check_spelling.problems(root)]


def test_the_real_tree_uses_american_spelling() -> None:
    """The repository itself passes."""
    assert found(check_spelling.REPOSITORY) == []


def test_a_british_word_is_named_with_its_american_form(tmp_path: Path) -> None:
    """In prose, at its line."""
    british, american = COLOR
    root = repository(tmp_path, {"README.md": f"# Clips\n\nThe {british} of a clip.\n"})
    assert found(root) == [f'README.md:3: "{british}" is British spelling: write "{american}"']


def test_the_parts_of_identifiers_are_checked(tmp_path: Path) -> None:
    """Split at case changes, underscores and digits."""
    british, _ = COLOR
    code = f"int default{british.title()}Value = 0;\nint {british.upper()}_RED = 1;\nint {british}2 = 2;\n"
    root = repository(tmp_path, {"src/core/Clip.cpp": code})
    assert [problem.split(": ", 1)[0] for problem in found(root)] == [
        "src/core/Clip.cpp:1",
        "src/core/Clip.cpp:2",
        "src/core/Clip.cpp:3",
    ]


def test_a_longer_word_that_holds_a_british_form_passes(tmp_path: Path) -> None:
    """Only whole words and whole identifier parts count."""
    british, _ = COLOR
    root = repository(tmp_path, {"notes.txt": f"{british}ful, multi{british}ed\n"})
    assert found(root) == []


def test_every_form_of_a_verb_in_ise_is_refused(tmp_path: Path) -> None:
    """The forms ending in -ise, -ised, -ises, -ising and -isation."""
    british, american = ("normalise", "normalize")
    forms = [british.removesuffix("e") + ending for ending in check_spelling.ENDINGS]
    root = repository(tmp_path, {"notes.txt": " ".join(forms) + "\n"})
    assert found(root) == [
        f'notes.txt:1: "{form}" is British spelling: write "{american.removesuffix("e") + ending}"'
        for form, ending in zip(forms, check_spelling.ENDINGS, strict=True)
    ]


def test_analysis_passes(tmp_path: Path) -> None:
    """The noun is spelled the same on both sides."""
    root = repository(tmp_path, {"notes.txt": "One analysis, two analyses.\n"})
    assert found(root) == []


def test_cells_under_a_not_column_pass(tmp_path: Path) -> None:
    """They show the forms to avoid; the other cells are checked."""
    british, american = COLOR
    table = f"| Write | Not |\n|---|---|\n| {american} | {british} |\n| {british} | {british} |\n\n{british}\n"
    root = repository(tmp_path, {"docs/rules.md": table})
    assert [problem.split(": ", 1)[0] for problem in found(root)] == ["docs/rules.md:4", "docs/rules.md:6"]


def test_a_quoted_british_form_passes_beside_its_quoted_american_form(tmp_path: Path) -> None:
    """Only the pair passes: alone, or unquoted, the British form is named."""
    british, american = COLOR
    lines = [
        f'Write "{american}", never "{british}".',
        f"Write `{american}`, never “{british}”.",
        f'Never "{british}".',
        f"Write {american}, never {british}.",
    ]
    root = repository(tmp_path, {"notes.txt": "\n".join(lines) + "\n"})
    assert [problem.split(": ", 1)[0] for problem in found(root)] == ["notes.txt:3", "notes.txt:4"]


@pytest.mark.parametrize(
    "name",
    [
        *check_spelling.LICENSE_TEXTS,
        "LICENSE.md",
        "THIRD-PARTY-NOTICES.md",
        "Cargo.lock",
        "package-lock.json",
        "licenses/zlib.txt",
        "src/vendor/lib.h",
    ],
)
def test_texts_that_others_write_pass(tmp_path: Path, name: str) -> None:
    """License texts, lock files and the licenses/ and vendor/ folders."""
    british, _ = COLOR
    root = repository(tmp_path, {name: f"{british}\n"})
    assert found(root) == []


def test_binary_and_untracked_files_pass(tmp_path: Path) -> None:
    """Git sees a file with a NUL byte as binary; an untracked file is not checked."""
    british, _ = COLOR
    root = repository(tmp_path, {"icon.png": b"\0" + british.encode()})
    (root / "draft.txt").write_text(british, encoding="utf-8")
    assert found(root) == []


def test_a_third_party_name_passes(tmp_path: Path) -> None:
    """The protocol's name passes, and the same British form elsewhere on the line does not."""
    british, american = CANCELED
    name = next(iter(check_spelling.THIRD_PARTY))
    root = repository(tmp_path, {"src/mcp/Server.cpp": f"send({name}); // the request was {british}\n"})
    assert found(root) == [f'src/mcp/Server.cpp:1: "{british}" is British spelling: write "{american}"']
