"""Tests for check_includes.py, on small trees and tables built in a temporary folder, and on the real tree."""

from pathlib import Path

import pytest

from tools import check_includes
from tools.check_includes import TablesError

TABLES = """\
# Architecture

## Include directions

| Module | Folder | May include | Why |
|---|---|---|---|
| `core` | `src/core/` | nothing | At the bottom. |
| `platform` | `src/platform/` | `core` | System code. |
| `engine` | `src/engine/` | `core` | Playback. |
| `ui` | `src/ui/` | `core`, `engine` | The interface. |
| `plugins` | `src/plugins/` | `core` | Not built yet. |

| Test folder | May include | Why |
|---|---|---|
| `tests/e2e/` | nothing | Through the API only. |
| `tests/tools/` | nothing | Python. |

| Library | Headers | Included only by |
|---|---|---|
| MLT | `<mlt++/` | `src/engine/` |
| Qt Widgets | `<QtWidgets/` | `src/ui/` |
| Qt docking | `<QtWidgets/QDockWidget>` | `src/ui/docking/` |
| The system's own APIs | `<windows.h>`, `<unistd.h>` | `src/platform/` |
| Catch2 | `<catch2/` | `tests/` |

1. **A project header is included in quotes.**
4. **A header at the top of a module's folder never includes MLT**, so it never leaks.

## Files and data
"""


def tree(root: Path, files: dict[str, str], tables: str = TABLES) -> Path:
    """Writes the tables page and the files, each given as its path and its text."""
    (root / "docs").mkdir(parents=True)
    (root / "docs" / "architecture.md").write_text(tables, encoding="utf-8")
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return root


def found(root: Path) -> list[str]:
    return [str(problem) for problem in check_includes.problems(root)]


def test_the_real_tree_follows_the_directions() -> None:
    assert found(check_includes.REPOSITORY) == []


def test_includes_that_follow_the_tables_pass(tmp_path: Path) -> None:
    """Modules, their tests, fakes in a test folder and libraries where the tables allow them."""
    root = tree(
        tmp_path,
        {
            "src/core/Clock.h": "#include <QtCore/QString>\n",
            "src/core/detail/Ticks.h": "",
            "src/core/Clock.cpp": '#include "core/Clock.h"\n#include "core/detail/Ticks.h"\n',
            "src/engine/Player.cpp": '#include "core/Clock.h"\n#include <mlt++/Mlt.h>\n',
            "src/platform/Streams.cpp": "#include <windows.h>\n",
            "src/ui/docking/Docks.cpp": "#include <QtWidgets/QDockWidget>\n",
            "src/ui/Window.cpp": '#include "engine/Player.h"\n#include <QtWidgets/QLabel>\n',
            "src/engine/Player.h": "",
            "tests/core/FakeClock.h": '#include "core/Clock.h"\n',
            "tests/engine/PlayerTests.cpp": '#include "core/FakeClock.h"\n#include <catch2/catch_test_macros.hpp>\n',
            "tests/e2e/Cut.cpp": "#include <catch2/catch_test_macros.hpp>\n",
        },
    )
    assert found(root) == []


def test_an_include_the_module_table_does_not_allow_is_named(tmp_path: Path) -> None:
    """The core may include nothing, and engine may not include ui."""
    root = tree(
        tmp_path,
        {
            "src/core/Clock.cpp": '#include "engine/Player.h"\n',
            "src/engine/Player.h": '#include "ui/Window.h"\n',
            "src/ui/Window.h": "",
        },
    )
    assert found(root) == [
        (
            'src/core/Clock.cpp:1: "engine/Player.h" is engine\'s header, and src/core/ may not include engine'
            " (docs/architecture.md)"
        ),
        (
            'src/engine/Player.h:1: "ui/Window.h" is ui\'s header, and src/engine/ may not include ui'
            " (docs/architecture.md)"
        ),
    ]


def test_a_quoted_include_that_is_not_by_its_path_from_src_is_named(tmp_path: Path) -> None:
    """Rule 1: a project header by its path from src/, a library header with <>."""
    root = tree(
        tmp_path, {"src/core/Clock.cpp": '#include "Clock.h"\n#include "QtCore/QString"\n', "src/core/Clock.h": ""}
    )
    message = (
        "is none of the project's headers by its path from src/: include a project header by that path,"
        " and a library header with <>"
    )
    assert found(root) == [
        f'src/core/Clock.cpp:1: "Clock.h" {message}',
        f'src/core/Clock.cpp:2: "QtCore/QString" {message}',
    ]


def test_a_qt_header_without_its_folder_is_named(tmp_path: Path) -> None:
    """Rule 2: <QString> hides which Qt module it is."""
    root = tree(tmp_path, {"src/core/Clock.cpp": "#include <QString>\n#include <QtCore/QString>\n"})
    assert found(root) == [
        "src/core/Clock.cpp:1: <QString> is a Qt header without its module's folder: include it as <QtModule/QString>"
    ]


def test_another_modules_detail_files_are_named(tmp_path: Path) -> None:
    """Rule 3: detail/ belongs to its module."""
    root = tree(tmp_path, {"src/engine/Player.cpp": '#include "core/detail/Ticks.h"\n', "src/core/detail/Ticks.h": ""})
    assert found(root) == [
        'src/engine/Player.cpp:1: "core/detail/Ticks.h" is in core\'s detail/ folder, which only core includes'
    ]


def test_a_library_included_where_the_table_does_not_allow_it_is_named(tmp_path: Path) -> None:
    """The longest prefix wins: <QtWidgets/QDockWidget> is the docking row's, even in src/ui/."""
    root = tree(
        tmp_path,
        {
            "src/core/Clock.cpp": "#include <mlt++/Mlt.h>\n#include <unistd.h>\n",
            "src/ui/Window.cpp": "#include <QtWidgets/QDockWidget>\n",
        },
    )
    assert found(root) == [
        "src/core/Clock.cpp:1: <mlt++/Mlt.h> is MLT's, which only src/engine/ may include",
        "src/core/Clock.cpp:2: <unistd.h> is The system's own APIs's, which only src/platform/ may include",
        "src/ui/Window.cpp:1: <QtWidgets/QDockWidget> is Qt docking's, which only src/ui/docking/ may include",
    ]


def test_library_headers_are_compared_without_regard_to_case(tmp_path: Path) -> None:
    """Windows finds <Windows.h> as <windows.h>, so it is kept to the same folders."""
    root = tree(tmp_path, {"src/engine/Media.cpp": "#include <Windows.h>\n"})
    assert found(root) == [
        "src/engine/Media.cpp:1: <Windows.h> is The system's own APIs's, which only src/platform/ may include"
    ]


def test_a_cpp_file_directly_in_src_or_tests_is_named(tmp_path: Path) -> None:
    """No folder places it, so no row says what it may include."""
    root = tree(tmp_path, {"src/main.cpp": "#include <mlt++/Mlt.h>\n", "tests/Helpers.h": "", "tests/notes.txt": ""})
    message = "is a C++ file outside every folder the tables in docs/architecture.md name: move it into one"
    assert found(root) == [f"src/main.cpp: {message}", f"tests/Helpers.h: {message}"]


def test_a_test_folder_of_the_table_includes_its_own_headers(tmp_path: Path) -> None:
    """tests/e2e/ may include its own helpers, though it includes no module."""
    root = tree(tmp_path, {"tests/e2e/Helpers.h": "", "tests/e2e/Cut.cpp": '#include "e2e/Helpers.h"\n'})
    assert found(root) == []


def test_a_modules_top_header_never_includes_a_hidden_library(tmp_path: Path) -> None:
    """Rule 4: MLT stays out of engine's interface, though engine's sources and folders may include it."""
    root = tree(
        tmp_path,
        {
            "src/engine/Player.h": "#include <mlt++/Mlt.h>\n",
            "src/engine/Player.cpp": "#include <mlt++/Mlt.h>\n",
            "src/engine/detail/Producer.h": "#include <mlt++/Mlt.h>\n",
        },
    )
    assert found(root) == [
        "src/engine/Player.h:1: <mlt++/Mlt.h> is MLT's, which a header at the top of a module's folder never includes"
    ]


def test_a_modules_tests_include_only_what_its_row_lists(tmp_path: Path) -> None:
    """Rule 5, and a test folder of the table, which includes no module."""
    root = tree(
        tmp_path,
        {
            "src/engine/Player.h": "",
            "src/ui/Window.h": "",
            "tests/engine/PlayerTests.cpp": '#include "engine/Player.h"\n#include "ui/Window.h"\n',
            "tests/e2e/Cut.cpp": '#include "engine/Player.h"\n',
        },
    )
    assert found(root) == [
        (
            'tests/e2e/Cut.cpp:1: "engine/Player.h" is engine\'s header, and tests/e2e/ may not include engine'
            " (docs/architecture.md)"
        ),
        (
            'tests/engine/PlayerTests.cpp:2: "ui/Window.h" is ui\'s header, and tests/engine/ may not include ui'
            " (docs/architecture.md)"
        ),
    ]


def test_a_folder_the_tables_do_not_name_is_named(tmp_path: Path) -> None:
    """In src/ and tests/, whatever it holds; caches are left out."""
    root = tree(tmp_path, {"src/render/Job.cpp": "", "tests/fixtures/clip.txt": "", "tests/__pycache__/x.pyc": ""})
    message = "is a folder the tables in docs/architecture.md do not name: add its row there"
    assert found(root) == [f"src/render/: {message}", f"tests/fixtures/: {message}"]


def test_a_cycle_in_the_modules_table_is_named(tmp_path: Path) -> None:
    """The core including ui would close a loop through engine."""
    tables = TABLES.replace("| `core` | `src/core/` | nothing |", "| `core` | `src/core/` | `ui` |")
    root = tree(tmp_path, {}, tables)
    assert found(root) == ["docs/architecture.md: the modules' table has a cycle: core -> ui -> core"]


def test_rule_four_naming_a_library_the_table_does_not_is_refused(tmp_path: Path) -> None:
    """The check never guesses what rule 4 means."""
    root = tree(tmp_path, {}, TABLES.replace("never includes MLT**", "never includes MLT or FFmpeg**"))
    with pytest.raises(TablesError, match="rule 4 names libraries that the library table does not: ffmpeg"):
        check_includes.problems(root)
