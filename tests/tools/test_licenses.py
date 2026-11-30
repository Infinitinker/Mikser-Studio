"""Tests for licenses.py, on pacman databases and lists built in a temporary folder.

There is no test on the real tree: it needs the pinned MSYS2 packages installed, which CI's Licenses
job does before it runs the check.
"""

from pathlib import Path

import pytest

from tools import licenses
from tools.licenses import Allowance

PREFIX = licenses.PREFIX


def msys2(root: Path, packages: dict[str, list[str]], version: str = "1.0-1") -> Path:
    """A pacman local database with each package, by its short name, at version, with its license lines."""
    for name, license_lines in packages.items():
        folder = root / "var" / "lib" / "pacman" / "local" / f"{PREFIX}{name}-{version}"
        folder.mkdir(parents=True)
        lines = ["%NAME%", PREFIX + name, "", "%VERSION%", version, ""]
        if license_lines:
            lines += ["%LICENSE%", *license_lines, ""]
        (folder / "desc").write_text("\n".join(lines), encoding="utf-8")
    return root


def listing(*names: str, version: str = "1.0-1") -> str:
    return "# The list.\n#\n" + "".join(f"{PREFIX}{name} {version}\n" for name in names)


def found(tmp_path: Path, packages: dict[str, list[str]], exceptions: tuple[Allowance, ...] = ()) -> list[str]:
    """The problems as the check prints them, for those packages, all listed and installed."""
    problems, _ = licenses.problems(listing(*packages), msys2(tmp_path, packages), exceptions)
    return [str(problem) for problem in problems]


@pytest.mark.parametrize(
    "license_lines",
    [
        ["spdx:MIT"],
        ["spdx:GPL-2.0-or-later AND LGPL-2.1-or-later"],
        ["spdx:AFL-2.1 OR GPL-2.0-or-later"],
        ["spdx:(MIT OR FTL) AND Zlib"],
        ["spdx:Apache-2.0 WITH LLVM-exception"],
        ["spdx:LGPL-2.1-or-later", "documentation:spdx:GPL-3.0-or-later"],
    ],
)
def test_allowed_licenses_pass(tmp_path: Path, license_lines: list[str]) -> None:
    """An OR needs one allowed side, an AND every side; a part's spdx: prefix is read too."""
    assert found(tmp_path, {"lib": license_lines}) == []


@pytest.mark.parametrize(
    ("license_lines", "refused"),
    [
        (["spdx:MIT AND CC-BY-4.0"], '"CC-BY-4.0"'),
        (["spdx:MIT", "spdx:GPL-2.0-only"], '"GPL-2.0-only"'),
        (["spdx:GPL-2.0-only OR AFL-2.1"], '"GPL-2.0-only"'),
        (["spdx:GPL-3.0-or-later WITH GCC-exception-3.1"], '"GPL-3.0-or-later WITH GCC-exception-3.1"'),
        (["MIT"], '"MIT"'),
        (["custom"], '"custom"'),
        (["spdx:MIT AND"], '"spdx:MIT AND"'),
    ],
)
def test_licenses_not_on_the_allow_list_are_refused(tmp_path: Path, license_lines: list[str], refused: str) -> None:
    """Every line applies; a WITH is judged whole; a line without spdx:, or that does not parse, is not guessed."""
    message = "which is not on the allow list in tools/licenses.py and has no exception for it there"
    assert found(tmp_path, {"lib": license_lines}) == [f"tools/msys2-packages.txt:3: lib is under {refused}, {message}"]


def test_a_package_without_a_license_is_named(tmp_path: Path) -> None:
    """No license is not an allowed one."""
    assert found(tmp_path, {"lib": []}) == [
        "tools/msys2-packages.txt:3: lib names no license in pacman's database, so the check cannot judge it"
    ]


def test_of_two_refused_choices_the_one_with_fewer_licenses_is_named(tmp_path: Path) -> None:
    """Either side of the OR would do; the smaller one is reported."""
    problems = found(tmp_path, {"lib": ["spdx:(AFL-2.1 AND CC-BY-4.0) OR FTL"]})
    assert problems[0].split(" is under ")[1].startswith('"FTL",')


def test_an_exception_allows_a_license_for_its_package_only(tmp_path: Path) -> None:
    """By the package's exact name: another package under the same license is still refused."""
    exception = Allowance("gcc", "custom", "Its reason.")
    problems = found(tmp_path, {"gcc": ["custom"], "gcc-libs": ["custom"]}, (exception,))
    assert [problem.split(" is under")[0] for problem in problems] == ["tools/msys2-packages.txt:4: gcc-libs"]


def test_an_exception_no_package_needs_is_named(tmp_path: Path) -> None:
    """Its package is not listed, or no longer under that license."""
    exceptions = (Allowance("gone", "custom", "Its reason."), Allowance("lib", "custom", "Its reason."))
    assert found(tmp_path, {"lib": ["spdx:MIT"]}, exceptions) == [
        'tools/licenses.py: no package needs the exception for gone\'s "custom": remove it',
        'tools/licenses.py: no package needs the exception for lib\'s "custom": remove it',
    ]


def test_the_exceptions_of_a_package_the_check_cannot_judge_are_not_named(tmp_path: Path) -> None:
    """Only the version mismatch is named, not the exception the package may still need."""
    root = msys2(tmp_path, {"lib": ["custom"]}, version="2.0-1")
    problems, _ = licenses.problems(listing("lib"), root, (Allowance("lib", "custom", "Its reason."),))
    assert [str(problem) for problem in problems] == [
        "tools/msys2-packages.txt:3: lib 1.0-1 is listed, but version 2.0-1 is installed: install the list first",
    ]


def test_a_listed_package_that_is_not_installed_as_listed_is_named(tmp_path: Path) -> None:
    """The check reads only the versions the list pins."""
    root = msys2(tmp_path, {"lib": ["spdx:MIT"]}, version="2.0-1")
    problems, checked = licenses.problems(listing("lib", "gone"), root, ())
    assert [str(problem) for problem in problems] == [
        "tools/msys2-packages.txt:3: lib 1.0-1 is listed, but version 2.0-1 is installed: install the list first",
        "tools/msys2-packages.txt:4: gone 1.0-1 is listed, but it is not installed: install the list first",
    ]
    assert checked == 0


def test_every_exception_is_for_a_license_not_on_the_allow_list() -> None:
    """An exception for an allowed license would never be used, and its reason would mislead."""
    assert [allowance for allowance in licenses.EXCEPTIONS if allowance.license in licenses.ALLOWED] == []
