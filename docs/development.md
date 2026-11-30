<!-- shared-start: the text up to shared-end is the same in every project; change it only where all projects change together. -->

# Development

How to set up Mikser Studio from source, run it, and run the checks and tests that every pull request must pass. [architecture.md](architecture.md) explains how the code is organized.

<!-- shared-end -->

## Requirements and setup on Windows

- [Git](https://git-scm.com/), on `PATH`, as its installer offers.
- [Python](https://www.python.org/downloads/) 3.13 from python.org, with the `py` launcher, for the repository's tools in `tools/`.
- [MSYS2](https://www.msys2.org/), installed in `C:\msys64`, with its UCRT64 packages at the versions `tools/msys2-packages.txt` lists: GCC, CMake, Ninja, Qt, Catch2, clang-format and clang-tidy, and what they depend on ([The MSYS2 packages](#the-msys2-packages) says why they are pinned).

The commands below run from the repository root. First the tools' virtual environment, in PowerShell or the Command Prompt:

```powershell
py -3.13 -m venv .venv
```
```powershell
.venv\Scripts\python -m pip install -e .[dev]
```

This installs the tools for the checks and tests (the `dev` extra); the project itself installs no Python package.

Then MSYS2's packages, at the list's versions, in the **MSYS2 UCRT64** shell. pacman downloads each file from MSYS2's repository and checks its signature:

```bash
pacman -U --needed $(.venv/Scripts/python tools/msys2_packages.py urls | tr -d '\r')
```

Check that what is installed matches the list, in PowerShell or the Command Prompt (with MSYS2 somewhere other than `C:\msys64`, set `MSYS2_ROOT` to its folder first):

```powershell
.venv\Scripts\python tools\msys2_packages.py check
```

The C++ commands below need MSYS2's UCRT64 `bin` folder first on `PATH`, which the **MSYS2 UCRT64** shell gives. Start it with the system's `PATH` after its own, so it finds Git for Windows, since the list does not install MSYS2's git:

```powershell
C:\msys64\msys2_shell.cmd -ucrt64 -use-full-path
```

Or put it first in PowerShell, for this window only:

```powershell
$env:PATH = "C:\msys64\ucrt64\bin;$env:PATH"
```

Either way, `python` there is MSYS2's own Python, 3.14, which the list brings in and the tools never use. Run the tools as `.venv\Scripts\python` (`.venv/Scripts/python` in the MSYS2 shell), or, in PowerShell, activate the venv (`.venv\Scripts\Activate.ps1`) after putting `ucrt64\bin` on `PATH`, so its `python` comes first.

## Running from source

Build the `debug` preset, in the **MSYS2 UCRT64** shell:

```bash
cmake --preset debug
```
```bash
cmake --build --preset debug
```

The presets are in `CMakePresets.json`: `debug` builds into `build/debug`, with the tests; `release` is an optimized build from source, into `build/release`; `ci` is what the Windows C++ checks build, a debug build with the compiler's warnings as errors; and `ci-sanitizers` is what the Linux C++ checks build, the same with AddressSanitizer and UndefinedBehaviorSanitizer. Each writes `compile_commands.json` for editors and clang-tidy.

So far the program checks its command line and chooses its instance, then ends: it has no window yet. `--help` lists its options:

```bash
build/debug/src/app/mikser-studio.exe --help
```

Run from source, it is **Mikser Studio Dev**, and with `MIKSERSTUDIO_INSTANCE=e2e`, **Mikser Studio E2E**, each with folders of its own ([architecture.md](architecture.md) describes them). On Windows it is a window program in every build: it writes `--help` and its errors to the standard streams it inherits, as in the MSYS2 shell, else to the console of the program that started it. PowerShell and the Command Prompt don't wait for a window program, so its text appears after their prompt; `start /wait` in the Command Prompt, or `Start-Process -Wait -NoNewWindow` in PowerShell, waits for it and gives its exit code. An option it doesn't know ends it with exit code 2, and an instance it refuses with 1.

### Trying its streams by hand

The tests start the program with pipes for its streams, as an MCP client does. The other starts on Windows are tried by hand, after a change to `src/platform/StandardStreams.cpp` or to the program's options, from the repository root with the `debug` build. That build loads Qt from MSYS2, so put `C:\msys64\ucrt64\bin` first on `PATH` in each window: `set PATH=C:\msys64\ucrt64\bin;%PATH%` in the Command Prompt, or the PowerShell line in [the setup](#requirements-and-setup-on-windows). Each is tried with three cases:
- `--help`, which writes the options and ends with 0;
- an option it doesn't know, such as `--hepl`, which writes an error and ends with 2;
- `MIKSERSTUDIO_INSTANCE=bad`, which writes an error and ends with 1.

From the Command Prompt, with `set MIKSERSTUDIO_INSTANCE=bad` first for the third case (`set MIKSERSTUDIO_INSTANCE=` removes it). The text appears in that console, and `echo %errorlevel%` shows the exit code:

```bat
start /wait build\debug\src\app\mikser-studio.exe --help
```

From PowerShell, with `$env:MIKSERSTUDIO_INSTANCE = 'bad'` first for the third case (`Remove-Item Env:MIKSERSTUDIO_INSTANCE` removes it). The text appears in that window, then the exit code:

```powershell
(Start-Process build\debug\src\app\mikser-studio.exe -ArgumentList --help -Wait -NoNewWindow -PassThru).ExitCode
```

With no standard streams and no console to write to, an error that stops the start is shown in a message box. To see it, set `MIKSERSTUDIO_INSTANCE` to `bad` in PowerShell as above, then start the program from `pythonw`, which has neither. The box says what the Command Prompt showed, and the exit code, 1, appears once it is closed:

```powershell
(Start-Process .venv\Scripts\pythonw.exe -ArgumentList '-c "import subprocess, sys; sys.exit(subprocess.run([''build\\debug\\src\\app\\mikser-studio.exe'']).returncode)"' -Wait -PassThru).ExitCode
```

## Checks

The `Checks` workflow (`.github/workflows/checks.yml`) runs every check below for each push to `main` and `dev` and for each pull request; a newer push cancels the run still going. Run them yourself before pushing. Its jobs:

- `Lint`: the include directions, American spelling and the words the terms refuse, once, on Linux.
- `Windows Python checks` and `Linux Python checks`: Ruff, mypy and the tools' tests, on each system.
- `Windows C++ checks`: clang-format, the `ci` build, clang-tidy and the tests, with the MSYS2 packages the list pins.
- `Linux C++ checks`: the `ci-sanitizers` build with Ubuntu 26.04's GCC 15, clang-tidy and the tests ([Linux checks on Windows (WSL)](#linux-checks-on-windows-wsl) runs them).
- `Licenses`: the licenses of the MSYS2 packages, on Windows.

Once a month Dependabot opens a pull request to `dev` with new versions of the actions the workflows and the shared actions in `.github/actions/` use (`.github/dependabot.yml`).

### Lint

Three checks that need only Python's standard library. The include directions: each module includes only what the tables under "Include directions" in [architecture.md](architecture.md#include-directions) allow. A new folder in `src/` or `tests/` fails the check until its row is written there.

```powershell
.venv\Scripts\python tools\check_includes.py
```

American spelling, in every file git tracks, code included. The British forms it refuses are listed in `tools/check_spelling.py`, with the few exceptions it allows.

```powershell
.venv\Scripts\python tools\check_spelling.py
```

The words the terms refuse, from the table at the end of [terms.md](terms.md#words-the-terms-check-refuses), in the Markdown files and in `src/`. A line that needs one of them says why in a comment, `terms-check: allow <word> (<reason>)`.

```powershell
.venv\Scripts\python tools\check_terms.py
```

### Python checks

The tools in `tools/` and their tests in `tests/tools/`, with Ruff, which `python -m ruff format` fixes the formatting of, mypy and pytest:

```powershell
.venv\Scripts\python -m ruff check
```
```powershell
.venv\Scripts\python -m ruff format --check
```
```powershell
.venv\Scripts\python -m mypy
```
```powershell
.venv\Scripts\python -m pytest
```

### Windows C++ checks

In the **MSYS2 UCRT64** shell. The formatting, with clang-format, configured in `.clang-format`. Only Windows checks it: MSYS2's Clang 23 is the one whose formatting counts, and Ubuntu's Clang 21 can format differently.

```bash
git ls-files '*.cpp' '*.h' | xargs clang-format --dry-run --Werror
```

The same with `-i` in place of `--dry-run --Werror` formats the files. Then the `ci` build, where GCC's warnings are errors:

```bash
cmake --preset ci
```
```bash
cmake --build --preset ci
```

clang-tidy, configured in `.clang-tidy`, where each check left out says why, reads that build's compile commands and reports the compiler's warnings too, as Clang sees them. Any finding fails it:

```bash
git ls-files '*.cpp' | xargs clang-tidy -p build/ci --quiet
```

Then the tests, written with Catch2, which ctest runs:

```bash
ctest --preset ci
```

A test is a `TEST_CASE` in the test file of the module it tests, in `tests/<module>/`. A new test file goes into the `TESTS` of its module's `mikserstudio_add_module` call, in `src/<module>/CMakeLists.txt`. The program's tests, in `tests/app/`, are the exception: they start the built program, so `src/app/CMakeLists.txt` builds them as a target of their own, `mikserstudio-app-tests`, and a new test file goes there. A new module is a folder in `src/` with a `CMakeLists.txt` that calls `mikserstudio_add_module` (`cmake/MikserStudioModule.cmake` describes it), an `add_subdirectory` in the root `CMakeLists.txt`, and its row under "Include directions" in [architecture.md](architecture.md#include-directions), written before its code.

### Licenses

Every license of the MSYS2 packages in `tools/msys2-packages.txt` must be on the allow list in `tools/licenses.py`, or be named for that one package in its `EXCEPTIONS`, with the reason. It reads the installed packages, at the list's versions, from pacman's database under `MSYS2_ROOT` (`C:\msys64` when it is not set):

```powershell
.venv\Scripts\python tools\licenses.py
```

It fails, naming them, on a license that is not allowed and on an exception no package needs any more.

## The MSYS2 packages

`tools/msys2-packages.txt` lists every MSYS2 UCRT64 package Mikser Studio is built and checked with, at exact versions: the roots it names, and every package they depend on. CI installs exactly those files from MSYS2's repository and fails on any other version, so a new MSYS2 package never breaks CI with no change of ours, and every developer builds with what CI builds with. Its header gives the date of the package database it was made from, which `docs/stack.md` names too.

The list is refreshed on purpose, in a commit of its own, before each release:

1. Run `pacman -Syu` on the development machine, and again if pacman updated its own core packages.
2. Write the list from what is installed: `.venv\Scripts\python tools\msys2_packages.py write`.
3. Rebuild, and run every check and test.
4. Update the MSYS2 column of `docs/stack.md`, and its database date.
5. Run the license check, `.venv\Scripts\python tools\licenses.py`.
6. Before the release, check the security notices of the listed packages, MSYS2's and their upstreams'.

Between refreshes, a development machine doesn't update MSYS2, or its versions drift from the list; `tools/msys2_packages.py check` reports that drift. A new library joins the list with the module that uses it: `.venv\Scripts\python tools\msys2_packages.py write --add <root>`, where `<root>` is the package's name without its `mingw-w64-ucrt-x86_64-` prefix. Old files stay on repo.msys2.org for a long time, but with no promise, so a list left far longer than a release cycle can stop installing; the refresh fixes it.

## End-to-end tests

They come with the first version's end-to-end test, which drives the app through its local API, and `e2e.yml`, the workflow that runs them, with it.

## Linux checks on Windows (WSL)

On Windows, the Linux jobs can run in WSL 2 with Ubuntu 26.04, the release the Linux runners use, in a clone of its own inside WSL: a `.venv` made on Windows doesn't run on Linux, and files on the Windows drives are slow to reach from WSL.

Run them before pushing a change that touches Linux: the platform code in `src/platform/`, paths, packaging, or the Linux CI jobs. Other changes can leave the Linux jobs to CI, which runs them for every push.

In the Ubuntu shell, install what the Linux jobs install, as the `linux-libraries` action (`.github/actions/linux-libraries`) lists it: GCC, CMake, Ninja, Qt 6 Base, Catch2 and clang-tidy:

```bash
sudo apt-get update && sudo apt-get install -y --no-install-recommends g++ cmake ninja-build qt6-base-dev catch2 clang-tidy
```

Ubuntu 26.04's own Python is newer than the 3.13 the tools use, so install 3.13 from the [deadsnakes PPA](https://launchpad.net/~deadsnakes/+archive/ubuntu/ppa), with venv, next to the system's Python:

```bash
sudo add-apt-repository -y ppa:deadsnakes/ppa && sudo apt-get install -y python3.13 python3.13-venv
```

Clone your Windows checkout into `~/Projekty`, so commits you haven't pushed are checked too, and set it up. If your checkout is somewhere other than `D:\Projekty\Mikser-Studio`, use its path (`D:\` is `/mnt/d/`), and replace `dev` with the branch you work on:

```bash
git clone --branch dev /mnt/d/Projekty/Mikser-Studio ~/Projekty/Mikser-Studio
```
```bash
cd ~/Projekty/Mikser-Studio && python3.13 -m venv .venv && .venv/bin/python -m pip install -e .[dev]
```

The clone is only for running the checks: make and commit changes in the Windows checkout, and `git pull --ff-only` in the clone brings them in (`git fetch`, then `git checkout <branch>`, another branch). Build and test in the clone, never in the checkout on `/mnt/d`.

Then, in `~/Projekty/Mikser-Studio`, with the environment active (`. .venv/bin/activate`), run what each Linux job runs.

**Lint** (`checks.yml`):

```bash
python tools/check_includes.py && python tools/check_spelling.py && python tools/check_terms.py
```

**Linux Python checks** (`checks.yml`):

```bash
python -m ruff check && python -m ruff format --check && python -m mypy && python -m pytest
```

**Linux C++ checks** (`checks.yml`), with GCC 15 and the sanitizers, and clang-tidy 21, which lints the Linux branches of the platform code:

```bash
cmake --preset ci-sanitizers && cmake --build --preset ci-sanitizers && git ls-files '*.cpp' | xargs clang-tidy -p build/ci-sanitizers --quiet && ctest --preset ci-sanitizers
```

<!-- shared-start: the text up to shared-end is the same in every project; change it only where all projects change together. -->

## Branches

`main` is the stable version and the default branch; day-to-day work happens on `dev`. Work on a branch from `dev` and open the pull request to `dev`; changes reach `main` only through a pull request from `dev`, merged with a merge commit, so `main` keeps the history of `dev`.

The Checks and the E2E tests run for every push to `main` and `dev`, merging a pull request too, and for every pull request; the release builds run for every pull request, for each release and on request.

<!-- shared-end -->
