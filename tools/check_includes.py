"""Checks that the C++ code in src/ and tests/ includes only what docs/architecture.md allows.

It reads the tables of the page's "Include directions" section: the modules and what each may
include, the test folders, and the library headers with the folders that may include them, where
the longest prefix wins. It follows the section's numbered rules:

1. a project header is included in quotes, by its path from src/ (or, for the tests' own headers,
   from tests/), and a library header with <>;
2. a Qt header is included with its module's folder (<QtCore/QString>, never <QString>);
3. no module includes another module's detail/ files;
4. a header at the top of a module's folder never includes the libraries rule 4 names;
5. tests/<module>/ may include its module, the modules its row lists, and those modules' test folders.

It also fails on a folder in src/ or tests/ that the tables do not name, on a C++ file directly in
src/ or tests/, and on a cycle in the modules' table. A row for a module not built yet is allowed.

Run it from anywhere; it checks the repository it is in:

    python tools/check_includes.py

It prints each problem as path:line: what is wrong, then their count, and exits with 1 if it found any.
"""

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

REPOSITORY = Path(__file__).resolve().parents[1]
ARCHITECTURE = PurePosixPath("docs/architecture.md")
SECTION = "## Include directions"
SOURCES = {".cpp", ".h", ".hpp"}
INCLUDE = re.compile(r'^\s*#\s*include\s*([<"])([^>"]+)[>"]')
QT_WITHOUT_FOLDER = re.compile(r"^Q[A-Z][A-Za-z0-9]*$")
CODE = re.compile(r"`([^`]+)`")


class TablesError(Exception):
    """The tables in docs/architecture.md could not be read."""


@dataclass
class Library:
    """A row of the library table."""

    name: str
    headers: list[str]
    """Each a prefix (<mlt++/) or a whole header (<portaudio.h>)."""
    included_by: list[str]
    """Folders, such as src/engine/ or tests/."""


@dataclass
class Tables:
    """What the "Include directions" section says."""

    modules: dict[str, list[str]] = field(default_factory=dict)
    """Each module and the modules it may include."""
    test_folders: dict[str, list[str]] = field(default_factory=dict)
    """Each test folder of the test folder table, such as tests/e2e/, and the modules it may include."""
    libraries: list[Library] = field(default_factory=list)
    hidden: list[str] = field(default_factory=list)
    """The libraries rule 4 keeps out of a module's top headers."""


@dataclass(frozen=True)
class Problem:
    """Something the check found: in a file, at a line, or with a folder (line 0)."""

    path: str
    line: int
    message: str

    def __str__(self) -> str:
        """The problem as path:line: what is wrong."""
        if self.line:
            return f"{self.path}:{self.line}: {self.message}"
        return f"{self.path}: {self.message}"


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _codes(cell: str) -> list[str]:
    """The names a cell lists in backticks; nothing for "nothing"."""
    return CODE.findall(cell)


def read_tables(text: str) -> Tables:
    """The tables and rule 4 of the "Include directions" section."""
    start = text.find(f"\n{SECTION}\n")
    if start == -1:
        message = f'{ARCHITECTURE} has no "{SECTION.removeprefix("## ")}" section.'
        raise TablesError(message)
    end = text.find("\n## ", start + 1)
    lines = text[start : end if end != -1 else len(text)].splitlines()
    tables = Tables()
    header: list[str] = []
    for line in lines:
        if not line.startswith("|"):
            header = []
            if line.startswith("4. "):
                tables.hidden = _rule_four(line)
            continue
        cells = _cells(line)
        if not header:
            header = cells
        elif set(cells[0]) <= {"-", ":"}:
            continue
        elif header[0] == "Module":
            tables.modules[_codes(cells[0])[0]] = _codes(cells[2])
        elif header[0] == "Test folder":
            tables.test_folders[_codes(cells[0])[0]] = _codes(cells[1])
        elif header[0] == "Library":
            tables.libraries.append(Library(cells[0], _codes(cells[1]), _codes(cells[2])))
    _name_hidden(tables)
    return tables


def _name_hidden(tables: Tables) -> None:
    """Checks that each table was read, and turns rule 4's lowercased names into the library table's."""
    if not tables.modules or not tables.libraries or not tables.hidden:
        message = f"{ARCHITECTURE}: the module table, the library table or rule 4 could not be read."
        raise TablesError(message)
    names = {library.name.lower(): library.name for library in tables.libraries}
    unknown = [name for name in tables.hidden if name not in names]
    if unknown:
        message = f"{ARCHITECTURE}: rule 4 names libraries that the library table does not: {', '.join(unknown)}."
        raise TablesError(message)
    tables.hidden = [names[name] for name in tables.hidden]


def _rule_four(line: str) -> list[str]:
    """The libraries rule 4 lists, lowercased: "never includes MLT, PortAudio, … or the later audio libraries"."""
    listed = line.split("never includes", 1)[1].split("**", 1)[0]
    return [name.strip().removeprefix("the ").lower() for name in re.split(r",|\bor\b", listed) if name.strip()]


def library_of(tables: Tables, header: str) -> Library | None:
    """The library a <header> belongs to, by the longest prefix; None for one the table does not name.

    Headers are compared without regard to case, as Windows finds them: <Windows.h> is <windows.h>.
    """
    best: tuple[int, Library] | None = None
    for library in tables.libraries:
        for entry in library.headers:
            name, wanted = header.lower(), entry.lower()
            matches = name == wanted if wanted.endswith(">") else name.startswith(wanted)
            if matches and (best is None or len(entry) > best[0]):
                best = (len(entry), library)
    return best[1] if best else None


def cycle(modules: dict[str, list[str]]) -> list[str]:
    """A cycle in the modules' table, as the modules along it, or nothing."""
    done: set[str] = set()

    def visit(module: str, path: list[str]) -> list[str]:
        if module in path:
            return [*path[path.index(module) :], module]
        if module in done:
            return []
        for included in modules.get(module, []):
            found = visit(included, [*path, module])
            if found:
                return found
        done.add(module)
        return []

    for module in modules:
        found = visit(module, [])
        if found:
            return found
    return []


@dataclass(frozen=True)
class Owner:
    """Where a file sits: in a module's folder of src/ or tests/, or in a test folder of the table."""

    module: str
    """The module, or the test folder (tests/e2e/) for one of the test folder table."""
    in_tests: bool
    allowed: frozenset[str]
    """The modules the file may include."""


def owner(tables: Tables, path: PurePosixPath) -> Owner | None:
    """Who a file in src/ or tests/ belongs to; None for a folder the tables do not name."""
    top, folder = path.parts[0], path.parts[1]
    if top == "src":
        if folder not in tables.modules:
            return None
        return Owner(folder, in_tests=False, allowed=frozenset([folder, *tables.modules[folder]]))
    test_folder = f"tests/{folder}/"
    if test_folder in tables.test_folders:
        return Owner(test_folder, in_tests=True, allowed=frozenset([folder, *tables.test_folders[test_folder]]))
    if folder in tables.modules:
        return Owner(folder, in_tests=True, allowed=frozenset([folder, *tables.modules[folder]]))
    return None


def folders(root: Path) -> list[PurePosixPath]:
    """The folders directly in src/ and tests/, leaving out caches and hidden folders (_ or . first)."""
    found = []
    for top in ("src", "tests"):
        base = root / top
        if base.is_dir():
            found += [
                PurePosixPath(top, entry.name)
                for entry in sorted(base.iterdir())
                if entry.is_dir() and not entry.name.startswith(("_", "."))
            ]
    return found


def loose_files(root: Path) -> list[PurePosixPath]:
    """The C++ files directly in src/ or tests/, outside every folder the tables name."""
    found = []
    for top in ("src", "tests"):
        base = root / top
        if base.is_dir():
            found += [
                PurePosixPath(top, entry.name)
                for entry in sorted(base.iterdir())
                if entry.is_file() and entry.suffix in SOURCES
            ]
    return found


def sources(root: Path, folder: PurePosixPath) -> list[PurePosixPath]:
    """The C++ files in a folder, relative to the repository."""
    return [
        PurePosixPath(path.relative_to(root).as_posix())
        for path in sorted((root / folder).rglob("*"))
        if path.suffix in SOURCES and not any(part.startswith(("_", ".")) for part in path.relative_to(root).parts)
    ]


def resolve(root: Path, name: str, *, in_tests: bool) -> PurePosixPath | None:
    """The project header a quoted include names, by its path from src/ or, in the tests, from tests/."""
    for top in ("src", "tests") if in_tests else ("src",):
        if (root / top / name).is_file():
            return PurePosixPath(top, name)
    return None


def judge_project(tables: Tables, path: PurePosixPath, place: Owner, header: PurePosixPath) -> str | None:
    """Why a file may not include a project header; None if it may."""
    module = header.parts[1]
    if module not in place.allowed:
        where = place.module if place.module.startswith("tests/") else f"{path.parts[0]}/{place.module}/"
        if module in tables.modules:
            return f"is {module}'s header, and {where} may not include {module} (docs/architecture.md)"
        return f"is in {header.parts[0]}/{module}/, which is not a module"
    if "detail" in header.parts[2:-1] and module != place.module:
        return f"is in {module}'s detail/ folder, which only {module} includes"
    return None


def judge_library(tables: Tables, path: PurePosixPath, name: str) -> list[str]:
    """Why a file may not include a library header; nothing if it may."""
    header = f"<{name}>"
    if QT_WITHOUT_FOLDER.match(name):
        return [f"{header} is a Qt header without its module's folder: include it as <QtModule/{name}>"]
    library = library_of(tables, header)
    if library is None:
        return []
    found = []
    if not any(str(path).startswith(folder) for folder in library.included_by):
        folders_listed = ", ".join(library.included_by)
        found.append(f"{header} is {library.name}'s, which only {folders_listed} may include")
    is_top_header = path.parts[0] == "src" and len(path.parts) == len(("src", "module", "File.h"))
    if is_top_header and path.suffix != ".cpp" and library.name in tables.hidden:
        found.append(f"{header} is {library.name}'s, which a header at the top of a module's folder never includes")
    return found


def problems(root: Path) -> list[Problem]:
    """Every include and folder in the repository at root that the tables do not allow."""
    tables = read_tables((root / ARCHITECTURE).read_text(encoding="utf-8"))
    found = []
    looped = cycle(tables.modules)
    if looped:
        found.append(Problem(str(ARCHITECTURE), 0, f"the modules' table has a cycle: {' -> '.join(looped)}"))
    for path in loose_files(root):
        message = "is a C++ file outside every folder the tables in docs/architecture.md name: move it into one"
        found.append(Problem(str(path), 0, message))
    for folder in folders(root):
        place = owner(tables, PurePosixPath(folder, "file"))
        if place is None:
            message = "is a folder the tables in docs/architecture.md do not name: add its row there"
            found.append(Problem(f"{folder}/", 0, message))
            continue
        for path in sources(root, folder):
            found += _file_problems(root, tables, path, place)
    return found


def _file_problems(root: Path, tables: Tables, path: PurePosixPath, place: Owner) -> list[Problem]:
    found = []
    for number, line in enumerate((root / path).read_text(encoding="utf-8").splitlines(), start=1):
        match = INCLUDE.match(line)
        if not match:
            continue
        name = match.group(2)
        if match.group(1) == "<":
            found += [Problem(str(path), number, message) for message in judge_library(tables, path, name)]
            continue
        header = resolve(root, name, in_tests=place.in_tests)
        if header is None:
            message = (
                f'"{name}" is none of the project\'s headers by its path from src/: include a project header'
                " by that path, and a library header with <>"
            )
            found.append(Problem(str(path), number, message))
        elif reason := judge_project(tables, path, place, header):
            found.append(Problem(str(path), number, f'"{name}" {reason}'))
    return found


def main() -> None:
    try:
        found = problems(REPOSITORY)
    except TablesError as error:
        sys.exit(str(error))
    if found:
        print("\n".join(str(problem) for problem in found))
        print(f"\n{len(found)} problems with the include directions in docs/architecture.md.")
        sys.exit(1)
    print("Every include follows the include directions in docs/architecture.md.")


if __name__ == "__main__":
    main()
