"""Tests for msys2_packages.py, on pacman databases built in a temporary folder.

They cover comparing versions, following dependencies and what packages provide, writing the list, and
checking an install against it.
"""

import datetime as dt
import os
from pathlib import Path

import pytest

from tools import msys2_packages
from tools.msys2_packages import Listed, Package, PackageError

P = msys2_packages.PREFIX
DATABASE_DAY = dt.datetime(2026, 11, 12, 10, 0, tzinfo=dt.UTC)


def install(root: Path, packages: list[Package], *, synced: dt.datetime = DATABASE_DAY) -> Path:
    """Writes pacman's local database for the packages under root, and a synced UCRT64 database."""
    local = root / "var" / "lib" / "pacman" / "local"
    for package in packages:
        folder = local / f"{package.name}-{package.version}"
        folder.mkdir(parents=True)
        lines = [f"%NAME%\n{package.name}\n", f"%VERSION%\n{package.version}\n", "%ARCH%\nany\n"]
        for field, values in (
            ("LICENSE", package.licenses),
            ("DEPENDS", package.depends),
            ("PROVIDES", package.provides),
        ):
            if values:
                lines.append(f"%{field}%\n" + "".join(f"{value}\n" for value in values))
        (folder / "desc").write_text("\n".join(lines), encoding="utf-8")
    sync = root / "var" / "lib" / "pacman" / "sync" / "ucrt64.db"
    sync.parent.mkdir(parents=True, exist_ok=True)
    sync.write_bytes(b"")
    os.utime(sync, (synced.timestamp(), synced.timestamp()))
    return root


@pytest.mark.parametrize(
    ("left", "right", "order"),
    [
        ("16.2.0-6", "16.2.0-6", 0),
        ("16.2.0-6", "16.2.0-7", -1),
        ("16.10.0-1", "16.2.0-1", 1),
        ("1.0a-1", "1.0-1", -1),
        ("1.0.1-1", "1.0-1", 1),
        ("1.0-1", "1.0.a-1", -1),
        ("14.0.0.r598.ge3d18511f-1", "14.0.0-1", 1),
        ("1~3.0.10-1", "3.0.10-1", 1),
        ("1~3.0.10-1", "2~1.0-1", -1),
        ("1~1.4.363.0-1", "1.5-1", 1),
        ("16.2.0-6", "16.2.0", 0),
        ("007-1", "7-1", 0),
    ],
)
def test_versions_compare_as_pacman_compares_them(left: str, right: str, order: int) -> None:
    """Epochs, releases, letters and leading zeros order as pacman's vercmp orders them."""
    assert msys2_packages.compare_versions(left, right) == order
    assert msys2_packages.compare_versions(right, left) == -order


def test_the_closure_follows_dependencies_and_what_packages_provide(tmp_path: Path) -> None:
    """MSYS2's sdl2-compat provides and replaces SDL2: a package that needs SDL2 gets sdl2-compat."""
    root = install(
        tmp_path,
        [
            Package(f"{P}app", "1.0-1", depends=(f"{P}SDL2>=2.30", f"{P}zlib")),
            Package(f"{P}sdl2-compat", "2.32.74-5", depends=(f"{P}sdl3",), provides=(f"{P}SDL2=2.32.74-5",)),
            Package(f"{P}sdl3", "3.4.20-1"),
            Package(f"{P}zlib", "1.4-2"),
            Package(f"{P}unused", "1.0-1"),
        ],
    )
    packages = msys2_packages.closure(msys2_packages.installed(root), [f"{P}app"])
    assert [package.name for package in packages] == [f"{P}app", f"{P}sdl2-compat", f"{P}sdl3", f"{P}zlib"]


def test_a_versioned_dependency_needs_a_versioned_provide(tmp_path: Path) -> None:
    """A package that provides a name without a version doesn't meet a dependency with a version."""
    root = install(
        tmp_path,
        [Package(f"{P}app", "1.0-1", depends=(f"{P}cc>=15",)), Package(f"{P}gcc", "16.2.0-6", provides=(f"{P}cc",))],
    )
    with pytest.raises(PackageError, match=r"cc>=15 is needed, and installed is .*gcc 16\.2\.0-6"):
        msys2_packages.closure(msys2_packages.installed(root), [f"{P}app"])


@pytest.mark.parametrize(
    ("constraint", "met"),
    [
        ("=1~3.0.10", True),
        ("=1~3.0.10-1", True),
        ("=3.0.10", False),
        (">=1~3.0", True),
        ("<1~3.0.10-2", True),
        ("<=1~3.0.9", False),
        (">2~0.1", False),
    ],
)
def test_version_constraints_are_met_or_refused(tmp_path: Path, constraint: str, *, met: bool) -> None:
    """Each operator, against a version with an epoch, with and without the release."""
    root = install(
        tmp_path,
        [Package(f"{P}app", "1.0-1", depends=(f"{P}pkgconf{constraint}",)), Package(f"{P}pkgconf", "1~3.0.10-1")],
    )
    packages = msys2_packages.installed(root)
    if met:
        assert len(msys2_packages.closure(packages, [f"{P}app"])) == len(("app", "pkgconf"))
    else:
        with pytest.raises(PackageError, match="is needed, and installed is"):
            msys2_packages.closure(packages, [f"{P}app"])


def test_a_dependency_that_is_not_installed_is_named(tmp_path: Path) -> None:
    """The error names the package to install."""
    root = install(tmp_path, [Package(f"{P}app", "1.0-1", depends=(f"{P}missing",))])
    with pytest.raises(PackageError, match=f"{P}missing is not installed"):
        msys2_packages.closure(msys2_packages.installed(root), [f"{P}app"])


def test_write_lists_the_closure_with_its_roots_and_the_database_day(tmp_path: Path) -> None:
    """Roots are added by their short or full names, marked, and removed again."""
    root = install(
        tmp_path / "msys64",
        [
            Package(f"{P}gcc", "16.2.0-6", depends=(f"{P}libgcc=16.2.0-6",)),
            Package(f"{P}libgcc", "16.2.0-6"),
            Package(f"{P}pkgconf", "1~3.0.10-1"),
        ],
    )
    path = tmp_path / "msys2-packages.txt"
    msys2_packages.write(path, root, add=["gcc", f"{P}pkgconf"])
    text = path.read_text(encoding="utf-8")
    assert "database\n# of 2026-11-12:" in text
    assert [line for line in text.splitlines() if not line.startswith("#")] == [
        f"{P}gcc 16.2.0-6 root",
        f"{P}libgcc 16.2.0-6",
        f"{P}pkgconf 1~3.0.10-1 root",
    ]
    msys2_packages.write(path, root, remove=["pkgconf"])
    assert msys2_packages.read_list(path) == [
        Listed(f"{P}gcc", "16.2.0-6", root=True),
        Listed(f"{P}libgcc", "16.2.0-6"),
    ]


def test_write_refuses_to_remove_what_is_not_a_root(tmp_path: Path) -> None:
    """Removing a name that is not a root is a mistake, not a no-op."""
    root = install(tmp_path / "msys64", [Package(f"{P}gcc", "16.2.0-6")])
    path = tmp_path / "msys2-packages.txt"
    msys2_packages.write(path, root, add=["gcc"])
    with pytest.raises(PackageError, match=f"Not a root of the list: {P}zlib"):
        msys2_packages.write(path, root, remove=["zlib"])


def test_urls_name_the_repository_files_with_the_epoch() -> None:
    """MSYS2's file names keep the epoch's ~."""
    assert msys2_packages.urls([Listed(f"{P}pkgconf", "1~3.0.10-1")]) == [
        f"https://repo.msys2.org/mingw/ucrt64/{P}pkgconf-1~3.0.10-1-any.pkg.tar.zst"
    ]


def test_the_check_allows_more_packages_and_the_exact_check_does_not(tmp_path: Path) -> None:
    """A developer may have more UCRT64 packages than the list; CI may not."""
    packages = msys2_packages.installed(
        install(
            tmp_path,
            [
                Package(f"{P}gcc", "16.2.0-7"),
                Package(f"{P}zlib", "1.4-2"),
                Package(f"{P}extra", "1.0-1"),
                Package("pacman", "6.1.0-21"),
            ],
        )
    )
    listed = [Listed(f"{P}gcc", "16.2.0-6", root=True), Listed(f"{P}zlib", "1.4-2"), Listed(f"{P}cmake", "4.4.5-1")]
    expected = [
        f"{P}gcc 16.2.0-6 is listed and 16.2.0-7 is installed",
        f"{P}cmake 4.4.5-1 is listed and not installed",
    ]
    assert msys2_packages.differences(listed, packages, exact=False) == expected
    assert msys2_packages.differences(listed, packages, exact=True) == [
        *expected,
        f"{P}extra 1.0-1 is installed and not listed",
    ]
    assert msys2_packages.differences([Listed(f"{P}zlib", "1.4-2")], packages, exact=False) == []


def test_the_exact_check_prints_the_base_without_comparing_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The base, pacman with it, is printed for the record, and never fail the check."""
    root = install(tmp_path / "msys64", [Package(f"{P}zlib", "1.4-2"), Package("pacman", "6.1.0-21")])
    path = tmp_path / "msys2-packages.txt"
    path.write_text(f"# A comment.\n{P}zlib 1.4-2 root\n", encoding="utf-8")
    assert msys2_packages.check(path, root, exact=True) == []
    assert capsys.readouterr().out == "MSYS2's base, not compared: pacman 6.1.0-21\n"


def test_a_line_that_is_not_a_package_is_refused(tmp_path: Path) -> None:
    """A Python-style pin is not a line of the list."""
    path = tmp_path / "msys2-packages.txt"
    path.write_text(f"{P}zlib==1.4-2\n", encoding="utf-8")
    with pytest.raises(PackageError, match="expected <name> <version>"):
        msys2_packages.read_list(path)
