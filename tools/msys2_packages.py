r"""Keeps tools/msys2-packages.txt, the exact MSYS2 UCRT64 packages Mikser Studio is built and checked with.

MSYS2 has no dated snapshots, so the list names each package's exact version, and CI installs those
files from MSYS2's repository. The list holds its roots, marked "root", and every package they depend
on, followed through the packages' dependencies and what each package provides, as pacman resolves
them. This reads pacman's local database files under MSYS2_ROOT (C:\msys64 when it is not set), so it
needs no pacman.

Run it from the repository root:

    python tools/msys2_packages.py write [--add ROOT] [--remove ROOT]
    python tools/msys2_packages.py urls
    python tools/msys2_packages.py check [--exact]

write recomputes the list from the installed packages, with roots added or removed, and fails on a
root or a dependency that is not installed or a version that does not meet a dependency's constraint.
urls prints the repository's URL of each package file. check prints every listed package that is not
installed at its version, and exits with 1 if there is one; with --exact, CI's check, the installed
UCRT64 packages must also be exactly the listed ones.
"""

import argparse
import datetime as dt
import os
import re
import sys
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

PREFIX = "mingw-w64-ucrt-x86_64-"
"""The start of every UCRT64 package's name."""
REPOSITORY = "https://repo.msys2.org/mingw/ucrt64"
LIST = Path(__file__).with_name("msys2-packages.txt")
DEFAULT_ROOT = Path("C:/msys64")
ROOT_MARK = "root"
BASE = ("bash", "msys2-runtime", "pacman")
"""MSYS2's own packages that check --exact prints for the record, without comparing them."""
HEADER = """\
# The MSYS2 UCRT64 packages Mikser Studio is built and checked with, from MSYS2's package database
# of {date}: the roots, marked "root", and every package they depend on, one per line as
# pacman -Q prints it. CI installs exactly these files from MSYS2's repository and fails on any
# other version. tools/licenses.py checks their licenses, and the sources zip will take their sources.
#
# Refreshed by hand, in a commit of its own, before each release, as "The MSYS2 packages" in
# docs/development.md describes. A new library joins it with the module that uses it:
#     python tools/msys2_packages.py write --add <root>
"""
DEPENDENCY = re.compile(r"^(?P<name>[^<>=]+)(?:(?P<operator><=|>=|<|>|=)(?P<version>.+))?$")


class PackageError(Exception):
    """A list that can't be written or read, with what to do about it."""


@dataclass(frozen=True)
class Package:
    """An installed package, as pacman's local database describes it."""

    name: str
    version: str
    depends: tuple[str, ...] = ()
    provides: tuple[str, ...] = ()
    licenses: tuple[str, ...] = ()


@dataclass(frozen=True)
class Listed:
    """A line of the list."""

    name: str
    version: str
    root: bool = False


def fields(text: str) -> dict[str, list[str]]:
    """The fields of a pacman database file: each %NAME% line and the lines under it up to a blank one."""
    found: dict[str, list[str]] = {}
    current: list[str] | None = None
    for line in text.splitlines():
        if len(line) > 1 and line.startswith("%") and line.endswith("%"):
            current = found.setdefault(line.strip("%"), [])
        elif not line:
            current = None
        elif current is not None:
            current.append(line)
    return found


def installed(msys2_root: Path) -> dict[str, Package]:
    """Every installed package, by name, read from pacman's local database."""
    database = msys2_root / "var" / "lib" / "pacman" / "local"
    if not database.is_dir():
        message = f"MSYS2's package database is not in {database}: set MSYS2_ROOT to the folder MSYS2 is in."
        raise PackageError(message)
    packages = {}
    for desc in sorted(database.glob("*/desc")):
        values = fields(desc.read_text(encoding="utf-8"))
        package = Package(
            name=values["NAME"][0],
            version=values["VERSION"][0],
            depends=tuple(values.get("DEPENDS", ())),
            provides=tuple(values.get("PROVIDES", ())),
            licenses=tuple(values.get("LICENSE", ())),
        )
        packages[package.name] = package
    return packages


def _skip(text: str, start: int, wanted: Callable[[str], bool]) -> int:
    """The index of the first character from start on that is not wanted."""
    while start < len(text) and wanted(text[start]):
        start += 1
    return start


def _compare_part(left: str, right: str) -> int:  # noqa: C901, PLR0911 - pacman's rpmvercmp, step by step
    """Compares two parts of a version as pacman's rpmvercmp does: -1, 0 or 1.

    Runs of digits and of letters are compared in turn, numbers as numbers; a run of digits is newer
    than one of letters.
    """
    if left == right:
        return 0
    one = two = 0
    while one < len(left) and two < len(right):
        start_one, start_two = one, two
        one = _skip(left, one, lambda character: not character.isalnum())
        two = _skip(right, two, lambda character: not character.isalnum())
        if one == len(left) or two == len(right):
            break
        if one - start_one != two - start_two:
            return -1 if one - start_one < two - start_two else 1
        start_one, start_two = one, two
        numeric = left[one].isdigit()
        kind: Callable[[str], bool] = str.isdigit if numeric else str.isalpha
        one, two = _skip(left, one, kind), _skip(right, two, kind)
        first, second = left[start_one:one], right[start_two:two]
        if not second:
            return 1 if numeric else -1
        if numeric:
            first, second = first.lstrip("0"), second.lstrip("0")
            if len(first) != len(second):
                return 1 if len(first) > len(second) else -1
        if first != second:
            return 1 if first > second else -1
    rest_left, rest_right = left[one:], right[two:]
    if not rest_left and not rest_right:
        return 0
    # A version with more left is newer, unless what it has more of starts with a letter: 1.0a is older than 1.0.
    if (not rest_left and not rest_right[0].isalpha()) or (rest_left and rest_left[0].isalpha()):
        return -1
    return 1


def _split_version(version: str) -> tuple[str, str, str | None]:
    """A version's epoch, version and release: 1~3.0.10-1 is ("1", "3.0.10", "1").

    MSYS2 writes the epoch with ~ where pacman elsewhere writes :; a version without one has the epoch 0.
    """
    epoch, separator, rest = version.partition("~")
    if not separator or not epoch.isdigit():
        epoch, rest = "0", version
    upstream, dash, release = rest.rpartition("-")
    if not dash:
        return epoch, rest, None
    return epoch, upstream, release


def compare_versions(left: str, right: str) -> int:
    """Compares two package versions, [epoch~]version[-release], as pacman does: -1, 0 or 1.

    The releases are compared only when both versions have one, so 16.2.0-6 meets =16.2.0.
    """
    left_epoch, left_version, left_release = _split_version(left)
    right_epoch, right_version, right_release = _split_version(right)
    order = _compare_part(left_epoch, right_epoch) or _compare_part(left_version, right_version)
    if order or left_release is None or right_release is None:
        return order
    return _compare_part(left_release, right_release)


def satisfies(version: str, operator: str, wanted: str) -> bool:
    """Whether a version meets a dependency's constraint, such as >= 1.2."""
    order = compare_versions(version, wanted)
    return {"=": order == 0, "<": order < 0, "<=": order <= 0, ">": order > 0, ">=": order >= 0}[operator]


def provider(packages: dict[str, Package], dependency: str) -> Package:
    """The installed package that meets a dependency: the package of that name, or one that provides it."""
    match = DEPENDENCY.match(dependency)
    if not match:
        message = f"{dependency!r} is not a dependency pacman's database writes."
        raise PackageError(message)
    name, operator, wanted = match["name"], match["operator"], match["version"]
    candidates: list[tuple[Package, str | None]] = []
    if name in packages:
        candidates.append((packages[name], packages[name].version))
    for package in packages.values():
        for provided in package.provides:
            provided_name, _, provided_version = provided.partition("=")
            if provided_name == name:
                candidates.append((package, provided_version or None))
    if not candidates:
        message = f"{name} is not installed. Install it in MSYS2 (pacman -S {name}), then run this again."
        raise PackageError(message)
    for package, version in candidates:
        if operator is None or (version is not None and satisfies(version, operator, wanted)):
            return package
    installed_versions = ", ".join(f"{package.name} {package.version}" for package, _ in candidates)
    message = f"{dependency} is needed, and installed is {installed_versions}. Update MSYS2, then run this again."
    raise PackageError(message)


def closure(packages: dict[str, Package], roots: Iterable[str]) -> list[Package]:
    """The roots and every package they depend on, sorted by name."""
    found: dict[str, Package] = {}
    waiting = [provider(packages, root) for root in roots]
    while waiting:
        package = waiting.pop()
        if package.name in found:
            continue
        found[package.name] = package
        waiting += [provider(packages, dependency) for dependency in package.depends]
    return sorted(found.values(), key=lambda package: package.name)


def full_name(root: str) -> str:
    """A root's full package name: gcc becomes mingw-w64-ucrt-x86_64-gcc."""
    return root if root.startswith(PREFIX) else PREFIX + root


def read_list(path: Path) -> list[Listed]:
    """The packages of the list, without its comments."""
    listed = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) not in {2, 3} or parts[2:] not in ([], [ROOT_MARK]):
            message = f"{path}:{number}: expected <name> <version>, then {ROOT_MARK} for a root: {line}"
            raise PackageError(message)
        listed.append(Listed(parts[0], parts[1], root=len(parts) == len(("name", "version", ROOT_MARK))))
    return listed


def database_date(msys2_root: Path) -> str:
    """The day of the UCRT64 package database pacman last synced, as YYYY-MM-DD."""
    database = msys2_root / "var" / "lib" / "pacman" / "sync" / "ucrt64.db"
    if not database.is_file():
        message = f"MSYS2's UCRT64 package database is not in {database}: run pacman -Sy in MSYS2 first."
        raise PackageError(message)
    modified = dt.datetime.fromtimestamp(database.stat().st_mtime, tz=dt.UTC)
    return modified.date().isoformat()


def list_text(packages: Sequence[Package], roots: Iterable[str], date: str) -> str:
    """The list's file: its header, then each package, the roots marked."""
    root_names = set(roots)
    lines = [
        f"{package.name} {package.version}" + (f" {ROOT_MARK}" if package.name in root_names else "")
        for package in packages
    ]
    return HEADER.format(date=date) + "\n".join(lines) + "\n"


def write(path: Path, msys2_root: Path, add: Sequence[str] = (), remove: Sequence[str] = ()) -> list[Package]:
    """Writes the list again from the installed packages, with roots added or removed."""
    roots = {item.name for item in read_list(path) if item.root} if path.exists() else set()
    missing = sorted(full_name(root) for root in remove if full_name(root) not in roots)
    if missing:
        message = f"Not a root of the list: {', '.join(missing)}."
        raise PackageError(message)
    roots = (roots | {full_name(root) for root in add}) - {full_name(root) for root in remove}
    if not roots:
        message = "The list has no roots: name one with --add."
        raise PackageError(message)
    packages = closure(installed(msys2_root), sorted(roots))
    path.write_text(list_text(packages, roots, database_date(msys2_root)), encoding="utf-8", newline="\n")
    return packages


def file_name(item: Listed) -> str:
    """The package file's name in MSYS2's repository."""
    return f"{item.name}-{item.version}-any.pkg.tar.zst"


def urls(listed: Iterable[Listed]) -> list[str]:
    """The repository URL of each listed package's file."""
    return [f"{REPOSITORY}/{file_name(item)}" for item in listed]


def differences(listed: Sequence[Listed], packages: dict[str, Package], *, exact: bool) -> list[str]:
    """Every listed package that is not installed at its version.

    With exact, also every installed UCRT64 package that is not listed.
    """
    found = []
    for item in listed:
        package = packages.get(item.name)
        if package is None:
            found.append(f"{item.name} {item.version} is listed and not installed")
        elif package.version != item.version:
            found.append(f"{item.name} {item.version} is listed and {package.version} is installed")
    if exact:
        names = {item.name for item in listed}
        found += [
            f"{name} {packages[name].version} is installed and not listed"
            for name in sorted(packages)
            if name.startswith(PREFIX) and name not in names
        ]
    return found


def check(path: Path, msys2_root: Path, *, exact: bool) -> list[str]:
    """The differences between the list and the installed packages, printed with the base's versions."""
    packages = installed(msys2_root)
    if exact:
        base = ", ".join(f"{name} {packages[name].version}" for name in BASE if name in packages)
        print(f"MSYS2's base, not compared: {base}")
    return differences(read_list(path), packages, exact=exact)


def msys2_root() -> Path:
    """Where MSYS2 is: MSYS2_ROOT, else C:/msys64."""
    root = os.environ.get("MSYS2_ROOT")
    return Path(root) if root else DEFAULT_ROOT


def main(arguments: Sequence[str] | None = None) -> None:
    """Runs the subcommand the command line names."""
    parser = argparse.ArgumentParser(description="Keeps tools/msys2-packages.txt, MSYS2's pinned UCRT64 packages.")
    subcommands = parser.add_subparsers(dest="command", required=True)
    write_parser = subcommands.add_parser("write", help="recompute the list from the installed packages")
    write_parser.add_argument("--add", action="append", default=[], metavar="ROOT", help="add a root")
    write_parser.add_argument("--remove", action="append", default=[], metavar="ROOT", help="remove a root")
    subcommands.add_parser("urls", help="print the URL of each listed package's file")
    check_parser = subcommands.add_parser("check", help="compare the installed packages with the list")
    check_parser.add_argument("--exact", action="store_true", help="also fail on installed packages not listed")
    options = parser.parse_args(arguments)
    try:
        if options.command == "write":
            packages = write(LIST, msys2_root(), options.add, options.remove)
            print(f"Wrote {len(packages)} packages to {LIST.name}.")
        elif options.command == "urls":
            print("\n".join(urls(read_list(LIST))))
        else:
            found = check(LIST, msys2_root(), exact=options.exact)
            if found:
                print("\n".join(found))
                print(f"\n{len(found)} differences from {LIST.name}.")
                sys.exit(1)
            print(f"The installed packages match {LIST.name}.")
    except PackageError as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
