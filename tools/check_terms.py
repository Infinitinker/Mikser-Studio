"""Checks that the docs and the interface's texts never use the words the terms refuse.

It reads the words from the table under "Words the terms check refuses" in docs/terms.md, each with
the term to use instead, and looks for them in every tracked Markdown file and every tracked file in
src/, as whole words in any case, with a plural s. It skips the cells under a "Not" column, which
show the words to avoid. A line that needs one of the words carries, in a comment, the marker
`terms-check: allow <word> (<reason>)`, which allows that word on that line.

Run it from anywhere; it checks the repository it is in:

    python tools/check_terms.py

It prints each problem as path:line: what is wrong, then their count, and exits with 1 if it found any.
"""

import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

REPOSITORY = Path(__file__).resolve().parents[1]
TERMS = PurePosixPath("docs/terms.md")
SECTION = "## Words the terms check refuses"
MARKER = re.compile(r"terms-check: allow ([^()]+?) \(([^()]+)\)")
CELL_BORDER = re.compile(r"(?<!\\)\|")


class TermsError(Exception):
    """The table of refused words in docs/terms.md could not be read."""


@dataclass(frozen=True)
class Problem:
    """A refused word, at a line of a file."""

    path: str
    line: int
    message: str

    def __str__(self) -> str:
        """The problem as path:line: what is wrong."""
        return f"{self.path}:{self.line}: {self.message}"


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in CELL_BORDER.split(line.strip().strip("|"))]


def refused_words(text: str) -> dict[str, str]:
    """Each refused word of the section's table, lowercased, and the term to use instead."""
    text = f"\n{text}"
    start = text.find(f"\n{SECTION}\n")
    if start == -1:
        message = f'{TERMS} has no "{SECTION.removeprefix("## ")}" section.'
        raise TermsError(message)
    end = text.find("\n## ", start + 1)
    rows = [line for line in text[start : end if end != -1 else len(text)].splitlines() if line.startswith("|")]
    if len(rows) < len(("header", "separator", "row")) or _cells(rows[0]) != ["Not", "Use"]:
        message = f'{TERMS}: the "{SECTION.removeprefix("## ")}" section has no "| Not | Use |" table with rows.'
        raise TermsError(message)
    words = {}
    for row in rows[2:]:
        refused, use = _cells(row)
        for word in refused.split(","):
            words[word.strip().lower()] = use
    return words


def tracked_files(root: Path) -> list[PurePosixPath]:
    """The tracked Markdown files and the tracked files in src/, leaving out those git sees as binary."""
    git = shutil.which("git")
    if git is None:
        sys.exit("The terms check needs git, which is not on the PATH. Install git, then run the check again.")
    listed = subprocess.run(  # noqa: S603 - git with fixed arguments
        [git, "ls-files", "--eol", "-z", "--", "*.md", "src/"],
        cwd=root,
        capture_output=True,
        check=True,
        encoding="utf-8",
    ).stdout
    files = []
    for entry in listed.split("\0"):
        info, _, name = entry.partition("\t")
        if name and info.split()[0] != "i/-text":
            files.append(PurePosixPath(name))
    return files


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


def line_problems(words: dict[str, str], line: str) -> list[str]:
    """The refused words in one line, less those its markers allow."""
    allowed = {word.strip().lower() for word, _ in MARKER.findall(line)}
    found = []
    for word, use in words.items():
        if word in allowed:
            continue
        pattern = rf"(?<![A-Za-z0-9]){re.escape(word)}s?(?![A-Za-z0-9])"
        found += [
            f'"{match.group()}" is a word the terms refuse: write "{use}" ({TERMS})'
            for match in re.finditer(pattern, line, re.IGNORECASE)
        ]
    return found


def problems(root: Path) -> list[Problem]:
    """Every refused word in the repository at root."""
    words = refused_words((root / TERMS).read_text(encoding="utf-8"))
    found = []
    for path in tracked_files(root):
        file = root / path
        if not file.is_file():
            continue
        lines = file.read_text(encoding="utf-8", errors="replace").splitlines()
        if path.suffix == ".md":
            lines = without_not_cells(lines)
        for number, line in enumerate(lines, start=1):
            found += [Problem(str(path), number, message) for message in line_problems(words, line)]
    return found


def main() -> None:
    """Checks the repository and prints what it finds."""
    try:
        found = problems(REPOSITORY)
    except TermsError as error:
        sys.exit(str(error))
    if found:
        print("\n".join(str(problem) for problem in found))
        print(f"\n{len(found)} words that {TERMS} refuses.")
        sys.exit(1)
    print(f"No file uses a word that {TERMS} refuses.")


if __name__ == "__main__":
    main()
