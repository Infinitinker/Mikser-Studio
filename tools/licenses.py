"""Checks that every MSYS2 package in tools/msys2-packages.txt is under a license on the allow list.

It reads each package's licenses from pacman's local database under MSYS2_ROOT (C:/msys64 when it
is not set), so run it where the pinned packages are installed:

    python tools/licenses.py

Each line of a package's license is a license of its own, and all of them apply. A line that starts
with "spdx:" (or "<part>:spdx:", such as "documentation:spdx:") is an SPDX expression: OR needs one
allowed side, AND needs every side, and "<license> WITH <exception>" is judged as a whole. Any other
line, such as "custom" or "LGPL3", is never guessed at: like a license not on the allow list, it is
allowed only for the package an entry in EXCEPTIONS names exactly, with the reason it may be used.

It prints each problem as path:line: what is wrong, then their count, and exits with 1 if it found
any, which includes an exception that no package needs any more.
"""

import os
import re
import sys
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

REPOSITORY = Path(__file__).resolve().parents[1]
LIST = Path("tools/msys2-packages.txt")
PREFIX = "mingw-w64-ucrt-x86_64-"
DEFAULT_ROOT = Path("C:/msys64")
SPDX_PREFIX = re.compile(r"^(?:[a-z-]+:)?spdx:")

PERMISSIVE = {"0BSD", "BSD-2-Clause", "BSD-3-Clause", "BSL-1.0", "ICU", "ISC", "MIT", "PSF-2.0", "Zlib", "ZPL-2.1"}
"""Permissive licenses, which the GPL-3.0 can take in: PSF-2.0 is Python's, and ZPL-2.1 the
MinGW-w64 runtime's."""
APACHE = {"Apache-2.0", "Apache-2.0 WITH LLVM-exception"}
"""The Apache-2.0, compatible with the GPL-3.0 but not with the GPL-2.0 alone; LLVM's exception only
adds permissions."""
PUBLIC_DOMAIN = {"CC0-1.0"}
"""A public domain dedication."""
COPYLEFT = {
    "GPL-2.0-or-later",
    "GPL-3.0-only",
    "GPL-3.0-or-later",
    "LGPL-2.0-or-later",
    "LGPL-2.1-or-later",
    "LGPL-3.0-only",
    "LGPL-3.0-or-later",
}
"""The GPL and LGPL versions a GPL-3.0 work can include."""
ALLOWED = frozenset(PERMISSIVE | APACHE | PUBLIC_DOMAIN | COPYLEFT)
"""The licenses compatible with GPL-3.0-or-later, as SPDX identifiers."""


class Allowance(NamedTuple):
    """A license allowed for one package only, by its name without the UCRT64 prefix, and why."""

    package: str
    license: str
    reason: str


GCC_RUNTIME = (
    "GCC and its runtime libraries: the GPL-3.0 with the GCC Runtime Library Exception, which lets"
    " programs built with GCC ship the runtime under their own license."
)
GCC_MANUALS = "GCC's manuals, which the app never ships."
BUILD_ONLY = "A build or check tool's part, which the app never ships."
EXCEPTIONS = (
    *(
        Allowance(package, license_id, reason)
        for package in ("gcc", "cc-libs", "libgcc", "libstdc++")
        for license_id, reason in (
            ("GPL-3.0-or-later WITH GCC-exception-3.1", GCC_RUNTIME),
            ("GFDL-1.3-or-later", GCC_MANUALS),
        )
    ),
    Allowance("bzip2", "custom", "bzip2's own BSD-style license (SPDX bzip2-1.0.6), as its LICENSE reads."),
    Allowance("ca-certificates", "MPL", f"The certificate bundle curl uses. {BUILD_ONLY}"),
    Allowance("ca-certificates", "GPL", f"The scripts that build the certificate bundle. {BUILD_ONLY}"),
    Allowance("gmp", "LGPL3", "GMP is under LGPL-3.0-or-later OR GPL-2.0-or-later, at the user's choice."),
    Allowance("gmp", "GPL", "GMP is under LGPL-3.0-or-later OR GPL-2.0-or-later, at the user's choice."),
    Allowance("libb2", "custom:CC0", "CC0-1.0, as its LICENSE reads."),
    Allowance("libjpeg-turbo", "custom:BSD-like", "The IJG, BSD-3-Clause and Zlib licenses, as its LICENSE.md reads."),
    Allowance("libpng", "custom", "The PNG Reference Library License version 2 (SPDX libpng-2.0), permissive."),
    Allowance("libtre", "BSD", "BSD-2-Clause, as its LICENSE reads."),
    Allowance("sqlite", "PublicDomain", "SQLite is in the public domain."),
    Allowance("tcl", "custom", f"Tcl's BSD-style license (SPDX TCL). {BUILD_ONLY}"),
    Allowance("tk", "custom", f"Tk's BSD-style license (SPDX TCL). {BUILD_ONLY}"),
    Allowance("tzdata", "custom: public domain", "The time zone database is in the public domain."),
    Allowance("windows-default-manifest", "custom:Public Domain", "A manifest GCC links in, in the public domain."),
    Allowance(
        "qt6-base",
        "LGPL-3.0-only WITH Qt-GPL-exception-1.0",
        "Qt's own code is LGPL-3.0-only, GPL-2.0-only or GPL-3.0-only at the user's choice; the exception"
        " covers the GPL tools' output. Mikser Studio takes Qt under the LGPL-3.0-only or GPL-3.0-only.",
    ),
    Allowance(
        "qt6-base",
        "GPL-2.0-only",
        "One choice of Qt's LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only, which MSYS2 lists with AND;"
        " Mikser Studio takes another of them.",
    ),
    Allowance("qt6-base", "AFL-2.1", "The D-Bus headers, under AFL-2.1 OR GPL-2.0-or-later: the GPL is taken."),
    Allowance("qt6-base", "CC-BY-4.0", "Images in Qt's documentation, which the app never ships."),
    Allowance("qt6-base", "GFDL-1.3-no-invariants-only", "Qt's documentation, which the app never ships."),
    Allowance(
        "qt6-base",
        "custom",
        "The permissive notices of the third-party code in Qt, which its qt_attribution.json files list.",
    ),
)
"""Licenses allowed for one package each."""


@dataclass(frozen=True)
class Problem:
    """What the check found: at a line of a file, or in a file (line 0)."""

    path: str
    line: int
    message: str

    def __str__(self) -> str:
        """The problem as path:line: what is wrong."""
        if self.line:
            return f"{self.path}:{self.line}: {self.message}"
        return f"{self.path}: {self.message}"


class Listed(NamedTuple):
    """A package of the list, with its line in the list file."""

    name: str
    version: str
    line: int


class Verdict(NamedTuple):
    """What the check found for one package."""

    package: str
    refused: tuple[str, ...]
    """Its licenses that are neither allowed nor excepted for it."""
    excepted: tuple[str, ...]
    """Its licenses allowed by an exception."""


def read_list(text: str) -> list[Listed]:
    """The packages of tools/msys2-packages.txt, by their names without the UCRT64 prefix."""
    found = []
    for number, line in enumerate(text.splitlines(), start=1):
        if line.strip() and not line.startswith("#"):
            name, version = line.split()[:2]
            found.append(Listed(name.removeprefix(PREFIX), version, number))
    return found


def installed(msys2_root: Path) -> dict[str, tuple[str, list[str]]]:
    """Each installed package's version and license lines, by its full name, from pacman's local database."""
    database = msys2_root / "var" / "lib" / "pacman" / "local"
    if not database.is_dir():
        sys.exit(f"MSYS2's package database is not in {database}: set MSYS2_ROOT to the folder MSYS2 is in.")
    packages = {}
    for desc in database.glob("*/desc"):
        fields: dict[str, list[str]] = {}
        key = ""
        for line in desc.read_text(encoding="utf-8").splitlines():
            if line.startswith("%") and line.endswith("%"):
                key = line.strip("%")
                fields[key] = []
            elif line and key:
                fields[key].append(line)
        packages[fields["NAME"][0]] = (fields["VERSION"][0], fields.get("LICENSE", []))
    return packages


def alternatives(license_line: str) -> list[frozenset[str]]:
    """The choices one license line offers, each the licenses that all apply.

    A line that is not an SPDX expression, or does not parse as one, is one license, taken as it is.
    """
    if not SPDX_PREFIX.match(license_line):
        return [frozenset({license_line})]
    expression = SPDX_PREFIX.sub("", license_line)
    try:
        return _Expression(expression).parse()
    except ValueError:
        return [frozenset({license_line})]


def judge(package: str, license_lines: Sequence[str], exceptions: Iterable[Allowance] = EXCEPTIONS) -> Verdict:
    """Which of a package's licenses are refused, and which allowed by an exception.

    All its lines apply; of the choices their ORs offer, the one with the fewest refused, then excepted,
    licenses counts. A line without spdx: is never on the allow list, even when it reads like an SPDX id.
    """
    excepted = {allowance.license for allowance in exceptions if allowance.package == package}
    not_spdx = {line for line in license_lines if not SPDX_PREFIX.match(line)}
    choices = [frozenset[str]()]
    for line in license_lines:
        choices = [left | right for left in choices for right in alternatives(line)]
    options = []
    for choice in choices:
        licenses = sorted(license_id for license_id in choice if license_id not in ALLOWED or license_id in not_spdx)
        refused = tuple(license_id for license_id in licenses if license_id not in excepted)
        allowed = tuple(license_id for license_id in licenses if license_id in excepted)
        options.append((refused, allowed))
    refused, allowed = min(options, key=lambda option: (len(option[0]), len(option[1])))
    return Verdict(package, refused, allowed)


class _Expression:
    """An SPDX license expression, read as the OR of choices, each the AND of licenses."""

    def __init__(self, text: str) -> None:
        self.tokens: list[str] = re.findall(r"[()]|[^\s()]+", text)
        self.position = 0

    def parse(self) -> list[frozenset[str]]:
        choices = self._or()
        if self.position != len(self.tokens):
            message = f"Unexpected {self.tokens[self.position]!r}"
            raise ValueError(message)
        return choices

    def _or(self) -> list[frozenset[str]]:
        choices = self._and()
        while self._take("OR"):
            choices = choices + self._and()
        return choices

    def _and(self) -> list[frozenset[str]]:
        choices = self._term()
        while self._take("AND"):
            rights = self._term()
            choices = [left | right for left in choices for right in rights]
        return choices

    def _term(self) -> list[frozenset[str]]:
        if self._take("("):
            choices = self._or()
            if not self._take(")"):
                message = "Missing )"
                raise ValueError(message)
            return choices
        name = self._identifier()
        if self._take("WITH"):
            name = f"{name} WITH {self._identifier()}"
        return [frozenset({name})]

    def _identifier(self) -> str:
        if self.position == len(self.tokens):
            message = "Missing a license"
            raise ValueError(message)
        token = self.tokens[self.position]
        if token in ("(", ")") or token.upper() in ("AND", "OR", "WITH"):
            message = f"Unexpected {token!r}"
            raise ValueError(message)
        self.position += 1
        return token

    def _take(self, token: str) -> bool:
        if self.position < len(self.tokens) and self.tokens[self.position].upper() == token:
            self.position += 1
            return True
        return False


def unused(verdicts: Iterable[Verdict], exceptions: Iterable[Allowance] = EXCEPTIONS) -> list[Allowance]:
    """The exceptions no package needs: its package is not listed, or no longer under that license."""
    used = {(verdict.package, license_id) for verdict in verdicts for license_id in verdict.excepted}
    return [allowance for allowance in exceptions if (allowance.package, allowance.license) not in used]


def problems(
    list_text: str, msys2_root: Path, exceptions: Sequence[Allowance] = EXCEPTIONS
) -> tuple[list[Problem], int]:
    """What is wrong with the listed packages' licenses, and how many packages were checked."""
    packages = installed(msys2_root)
    found = []
    verdicts = []
    unjudged = set()
    for listed in read_list(list_text):
        version, license_lines = packages.get(PREFIX + listed.name, ("", []))
        if version != listed.version:
            where = f"version {version} is installed" if version else "it is not installed"
            message = f"{listed.name} {listed.version} is listed, but {where}: install the list first"
            found.append(Problem(str(LIST.as_posix()), listed.line, message))
            unjudged.add(listed.name)
            continue
        if not license_lines:
            message = f"{listed.name} names no license in pacman's database, so the check cannot judge it"
            found.append(Problem(str(LIST.as_posix()), listed.line, message))
            unjudged.add(listed.name)
            continue
        verdict = judge(listed.name, license_lines, exceptions)
        verdicts.append(verdict)
        if verdict.refused:
            refused = ", ".join(f'"{license_id}"' for license_id in verdict.refused)
            message = (
                f"{listed.name} is under {refused}, which is not on the allow list in tools/licenses.py"
                " and has no exception for it there"
            )
            found.append(Problem(str(LIST.as_posix()), listed.line, message))
    # A package the check could not judge may still need its exceptions, so they are not called unused.
    for allowance in unused(verdicts, [allowance for allowance in exceptions if allowance.package not in unjudged]):
        message = f'no package needs the exception for {allowance.package}\'s "{allowance.license}": remove it'
        found.append(Problem("tools/licenses.py", 0, message))
    return found, len(verdicts)


def main() -> None:
    msys2_root = Path(os.environ.get("MSYS2_ROOT") or DEFAULT_ROOT)
    found, checked = problems((REPOSITORY / LIST).read_text(encoding="utf-8"), msys2_root)
    if found:
        print("\n".join(str(problem) for problem in found))
        print(f"\n{len(found)} problems with the packages' licenses.")
        sys.exit(1)
    print(f"All {checked} packages in {LIST.as_posix()} are under allowed licenses.")


if __name__ == "__main__":
    main()
