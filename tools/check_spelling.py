"""Checks that every tracked text file uses American spelling, code included.

It refuses a short list of British forms, matched as whole words and as the parts of identifiers
split at case changes, underscores and digits, and names the American form to write instead. The
only exceptions are:

- license texts, lock files and the licenses/ and vendor/ folders, which others write;
- the cells under a "Not" column of a Markdown table, which show the forms to avoid;
- a quoted British form when its American form is quoted on the same line, as in this tool's own
  lists, which is why each entry there is a pair on one line;
- the third-party names in THIRD_PARTY, each with its reason.

Run it from anywhere; it checks the repository it is in:

    python tools/check_spelling.py

It prints each problem as path:line: what is wrong, then their count, and exits with 1 if it found any.
"""

import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

REPOSITORY = Path(__file__).resolve().parents[1]

WORDS = (
    ("colour", "color"),
    ("colours", "colors"),
    ("coloured", "colored"),
    ("centre", "center"),
    ("centres", "centers"),
    ("centred", "centered"),
    ("grey", "gray"),
    ("greys", "grays"),
    ("cancelled", "canceled"),
    ("cancelling", "canceling"),
    ("behaviour", "behavior"),
    ("behaviours", "behaviors"),
    ("favourite", "favorite"),
    ("favourites", "favorites"),
    ("licence", "license"),
    ("licences", "licenses"),
    ("analyse", "analyze"),
    ("analysed", "analyzed"),
    ("analysing", "analyzing"),
    ("millimetre", "millimeter"),
    ("millimetres", "millimeters"),
    ("metre", "meter"),
    ("metres", "meters"),
    ("catalogue", "catalog"),
    ("catalogues", "catalogs"),
)
"""Each British form and its American form."""

VERBS = (
    ("initialise", "initialize"),
    ("normalise", "normalize"),
    ("organise", "organize"),
    ("recognise", "recognize"),
    ("serialise", "serialize"),
    ("summarise", "summarize"),
    ("optimise", "optimize"),
    ("customise", "customize"),
    ("prioritise", "prioritize"),
    ("visualise", "visualize"),
)
"""Verbs whose forms in ENDINGS are refused too."""

ENDINGS = ("e", "ed", "es", "ing", "ation")

THIRD_PARTY = {
    "notifications/cancelled": "MCP's notification for a canceled request: a protocol name the code sends as it is",
}
"""Names that others chose, which the code must write as they are, each with its reason."""

LICENSE_TEXTS = ("LICENSE", "LICENCE", "NOTICE", "COPYING", "COPYRIGHT")
OTHERS_FOLDERS = ("licenses", "vendor")
LETTERS = re.compile(r"[A-Za-z]+")
PARTS = re.compile(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])")
OPENING_QUOTES = "\"'`“‘"  # noqa: RUF001 - the curly quotes are what the check looks for
CLOSING_QUOTES = "\"'`”’"  # noqa: RUF001 - the curly quotes are what the check looks for
CELL_BORDER = re.compile(r"(?<!\\)\|")


def refused_forms() -> dict[str, str]:
    """Every refused form, lowercased, and its American form."""
    forms = dict(WORDS)
    for british, american in VERBS:
        for ending in ENDINGS:
            forms[british.removesuffix("e") + ending] = american.removesuffix("e") + ending
    return forms


REFUSED = refused_forms()


@dataclass(frozen=True)
class Problem:
    """A British form, at a line of a file."""

    path: str
    line: int
    message: str

    def __str__(self) -> str:
        """The problem as path:line: what is wrong."""
        return f"{self.path}:{self.line}: {self.message}"


def tracked_text_files(root: Path) -> list[PurePosixPath]:
    """The files git tracks in the repository at root, leaving out those it sees as binary."""
    git = shutil.which("git")
    if git is None:
        sys.exit("The spelling check needs git, which is not on the PATH. Install git, then run the check again.")
    listed = subprocess.run(  # noqa: S603 - git with fixed arguments
        [git, "ls-files", "--eol", "-z"], cwd=root, capture_output=True, check=True, encoding="utf-8"
    ).stdout
    files = []
    for entry in listed.split("\0"):
        info, _, name = entry.partition("\t")
        if name and info.split()[0] != "i/-text":
            files.append(PurePosixPath(name))
    return files


def is_others(path: PurePosixPath) -> bool:
    """Whether a file is a license text, a lock file or in a folder of others' files."""
    stem = path.name.split(".", 1)[0]
    return (
        stem in LICENSE_TEXTS
        or path.name.startswith("THIRD-PARTY-NOTICES")
        or path.name.endswith(".lock")
        or stem.endswith("-lock")
        or any(part in OTHERS_FOLDERS for part in path.parts[:-1])
    )


def without_not_cells(lines: list[str]) -> list[str]:
    """The lines of a Markdown file, with the cells under a "Not" column emptied."""
    result = []
    header: list[str] = []
    for line in lines:
        if not line.lstrip().startswith("|"):
            header = []
            result.append(line)
            continue
        cells = CELL_BORDER.split(line.strip().strip("|"))
        if not header:
            header = [cell.strip() for cell in cells]
            result.append(line)
            continue
        kept = ["" if column < len(header) and header[column] == "Not" else cell for column, cell in enumerate(cells)]
        result.append("|".join(kept))
    return result


def _quoted(line: str, start: int, end: int) -> bool:
    before, after = line[start - 1 : start] if start else "", line[end : end + 1]
    return bool(before) and before in OPENING_QUOTES and bool(after) and after in CLOSING_QUOTES


def _quoted_anywhere(line: str, word: str) -> bool:
    pattern = f"[{OPENING_QUOTES}]{re.escape(word)}[{CLOSING_QUOTES}]"
    return re.search(pattern, line, re.IGNORECASE) is not None


def line_problems(line: str) -> list[str]:
    """What is wrong with the spelling of one line."""
    for name in THIRD_PARTY:
        line = line.replace(name, " " * len(name))
    found = []
    for run in LETTERS.finditer(line):
        for part in PARTS.finditer(run.group()):
            american = REFUSED.get(part.group().lower())
            if american is None:
                continue
            whole = part.group() == run.group()
            if whole and _quoted(line, run.start(), run.end()) and _quoted_anywhere(line, american):
                continue
            found.append(f'"{part.group()}" is British spelling: write "{american}"')
    return found


def problems(root: Path) -> list[Problem]:
    """Every British form in the tracked text files of the repository at root."""
    found = []
    for path in tracked_text_files(root):
        file = root / path
        if is_others(path) or not file.is_file():
            continue
        lines = file.read_text(encoding="utf-8", errors="replace").splitlines()
        if path.suffix == ".md":
            lines = without_not_cells(lines)
        for number, line in enumerate(lines, start=1):
            found += [Problem(str(path), number, message) for message in line_problems(line)]
    return found


def main() -> None:
    """Checks the repository and prints what it finds."""
    found = problems(REPOSITORY)
    if found:
        print("\n".join(str(problem) for problem in found))
        print(f"\n{len(found)} British forms; American spelling is the rule (CLAUDE.md).")
        sys.exit(1)
    print("Every tracked text file uses American spelling.")


if __name__ == "__main__":
    main()
