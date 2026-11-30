# Mikser Studio

A multimedia studio that the user shares with AI agents. Video comes first; sound and music editing grow to the level of a music studio such as LMMS. It works offline first: the connectors to AI services are optional. C++23 on Qt 6 and MLT, with Lua plugins, for Windows and Linux. The app has no feature yet: the first version imports, cuts and renders video, with its sound, and an agent can do all of it through the local API.

`README.md` is for users and `CONTRIBUTING.md` for contributors. Developer documentation is in `docs/`: `stack.md` (what Mikser Studio is built with, and why: the owner's decisions), `architecture.md` (the design, the code map, how the folders are organized, the include directions and the project file's room for later parts), `terms.md` and `interface-texts.md`, all written before any code, and `development.md` (setup on each system, running from source, every check, the end-to-end tests and the branches). `architecture.md` describes the code as it is, never a log of what changed. Keep them current when the code changes.

<!-- shared-start: the text up to shared-end is the same in every project; change it only where all projects change together. -->
- This file changes only with the owner’s approval. The owner gives it in this session, or in the session that coordinates the projects, which agrees each change with the owner: a brief from that session that quotes the owner’s words approving a change to this file is the owner’s approval. Apply such a change at once, even while the owner is away, and commit it with the brief’s other changes.
<!-- shared-end -->

## Language and naming

<!-- shared-start: the text up to shared-end is the same in every project; change it only where all projects change together. -->
- Everything is written in English: code, comments, docs, commit messages, CI and the interface. Other languages appear only as deliberate data, such as test data.
- American spelling: color, center, gray, canceled, behavior, initialize, license (the noun too), millimeter. “Dialogue” stays for spoken lines; “dialog” is a window.
- The interface’s texts follow the rules in `docs/interface-texts.md`.
- Each concept has one name, used in the interface, the code, file names, storage keys, the docs and commit messages: the terms in `docs/terms.md`.
<!-- shared-end -->

- The name is **Mikser Studio** in prose and the interface. The repository is `Infinitinker/Mikser-Studio`. Its machine forms: `mikser-studio` for the program (`mikser-studio --mcp` is its MCP mode), the Python package of the repository's own tools and the log file `mikser-studio.log`; `mikserstudio` for the C++ namespace and plugin ids; `MikserStudio::` for CMake targets; `MIKSERSTUDIO_` for macros and environment variables. Projects are `.msproj` files. The MIME type, the file-type names, the plugin manifest's file name and the VST3 host's program name are named here when their work starts.
- The app identifier is `io.github.infinitinker.mikserstudio`, and it never changes after a release. The data folder is `Mikser Studio` (`%LOCALAPPDATA%\Mikser Studio` on Windows, the XDG folders on Linux). The app run from source is **Mikser Studio Dev** (`io.github.infinitinker.mikserstudio.dev`) and the end-to-end tests run **Mikser Studio E2E** (`io.github.infinitinker.mikserstudio.e2e`), each with its own folders, so neither touches the installed app's files or takes over its single-instance lock.
- Release files are `MikserStudio-<version>-windows-x64-setup.exe`, `MikserStudio-<version>-third-party-notices.md` and `MikserStudio-<version>-sources.zip`; the Linux format is decided before the first release.

<!-- shared-start: the text up to shared-end is the same in every project; change it only where all projects change together. -->
- Files and folders are named in words joined by hyphens, never underscores: lowercase (`interface-texts.md`), and uppercase for the documents at the root (`THIRD-PARTY-NOTICES.md`). Names that a language, a tool or the forge fixes keep their form, such as GitHub’s `.github/ISSUE_TEMPLATE` and its forms.
<!-- shared-end -->

- Code files follow their language: C++ files in PascalCase, after the class or the job they hold (`CommandQueue.cpp`, `Logging.h`), with `main.cpp` for a program; QML components and CMake modules in PascalCase; Python and Lua modules in snake_case (`draw_icon.py`).

<!-- shared-start: the text up to shared-end is the same in every project; change it only where all projects change together. -->
- Commits follow Conventional Commits. The types `build`, `ci` and `docs` take no scope; the others name the part they change, from the list below, and leave the scope out when the change spans more than one part.
<!-- shared-end -->

- Commit scopes: `core`, `platform`, `project`, `engine`, `audio`, `render`, `api`, `mcp`, `ui`, `app`, `plugins`, `connectors`, `tools`, `release`.

## Open source

<!-- shared-start: the text up to shared-end is the same in every project; change it only where all projects change together. -->
- Write code, docs and commit history as if strangers will read them: no real names, personal paths, secrets or machine-specific settings anywhere in the repository or its history.
<!-- shared-end -->
- Mikser Studio is under **GPL-3.0-or-later** (`LICENSE`). Qt HttpServer is GPL-3.0-only, so a released build as a whole is under GPL-3.0.
- Every dependency's license must be compatible with GPL-3.0-or-later, checked before the dependency is added. Keep dependencies few and justified. The allow list is in `tools/licenses.py`, and the `Licenses` check in CI enforces it.
- Other open-source projects show how things are done: Kdenlive and Shotcut for editing on MLT, LMMS and Audacity for sound. Read them. Their code is adapted only where its license is compatible with GPL-3.0-or-later, as LMMS's GPL-2.0-or-later is, and it keeps its copyright notice.

## How decisions are made

- `docs/stack.md` holds the owner's decisions, each with one reason, made before the code it governs. A new dependency, a new language, a change to a part, code adapted from another project, removing a module or renaming anything stored (project-file keys, command names, settings) is decided the same way, by the owner, before any code depends on it. Never decide such a question and build on it in the same change.
- What `docs/stack.md` lists under "Not used, and why" stays out: among them KDDockWidgets, sol2, QML panels from plugins, `melt` as the render process, MLT's and Qt Multimedia's audio output, and GPU effects, a GPU compositor or monitor and hardware decoding before a measurement asks for them. Bringing one back is a change to `docs/stack.md`, decided first.
- The design of a part is written in `docs/architecture.md`, in a change of its own that the owner has approved, before its code.
- Work moves in small steps on `dev`: each passes every check and is reviewed before the next step builds on it. A branch that others build on is never rewritten.
- Depth before breadth: the first version works end to end, through the interface and through the local API, with an end-to-end test that drives it through the API, before the plugin host, connectors or audio plugins are started. Their room in the project file and the core's interfaces comes first, as Modularity says.
- Images, 3D and documents start only when the owner starts them. Breadth comes from open standards and round trips to other programs, never from their features rebuilt one by one.

## Principles

### Clean code

<!-- shared-start: the text up to shared-end is the same in every project; change it only where all projects change together. -->
- Small modules with one job each. Every module opens with a doc comment saying what that job is. If a file needs a section comment to separate unrelated parts, split it.
- No dead code, commented-out code or speculative abstractions. Shared code is built from the cases that exist, never for imagined ones.
<!-- shared-end -->
- A C++ file opens with a `//` or `/* */` comment, a Python module with a docstring.
- Errors are explicit, reported through `std::expected`, and never swallowed. An error a user sees says what happened, then what to do, in user terms.
- The app logs through its logger, never `std::cout`, `printf` or Lua's `print`.
- The app's tests are Catch2 v3, one test program per module, under CTest, with labels for slow and end-to-end runs; Qt Test's helpers only simulate input in interface tests. Tests live in `tests/`, mirroring the source folders (the repository's tools in `tests/tools/`), with their fakes; a plugin's specs stay in its `spec/` folder and run in the app's own plugin host. They run without the real app, hardware or network; what needs those sits behind an interface that can be faked. End-to-end tests live in `tests/e2e/` and run on request and in CI. A test can fail in CI: it never reads a path on one machine, never retries, never skips silently, and takes its time from one clock it controls.
- The project file and the workspace file carry a format version. A change that an older app would lose on re-save raises it and adds a migration; a file from a newer version is refused with a message to update Mikser Studio. Until the first release there is no backwards-compatibility code.

### Modularity

- The core is two libraries that link only Qt Core and jsoncons (for JSON Schema) and run without a window: `core`, for commands with JSON Schema, events with sequence numbers, jobs and agreement, and `project`, for the project model, undo and the project file. Tests, the API, headless runs and the render process use them as they are.
- Everything the user or an agent does is a command, so the interface, the local API, MCP and plugins work alike. The local API is HTTP on Qt HttpServer, on loopback only, with a session token. MCP is a mode of the same program, `mikser-studio --mcp`, over stdio: it passes commands to the running app and starts the app if none is running. MCP stays a layer over the API: a change in MCP never touches the core.
- The editor's own features are C++ modules; Lua 5.4, through its plain C API, is for plugins and connectors. A plugin runs on a thread of its own, in a sandbox with no `io`, `os`, `package`, `debug` or bytecode loading, and only the permissions its manifest declares. It reaches the app only through commands, events and jobs, and values cross as copies. The API that plugins call is described with LuaLS annotations. A connector or a plugin is added without changing the core or the interface, and without a new build of the app.
- MLT is used only inside the media engine module, and decodes the clips' audio. All sound plays through the app's own audio engine, on a real-time audio thread, through PortAudio, from the first version. CLAP, LV2 and the app's own instruments and effects run in the app's process; VST3 plugins run in a separate host process.
- Video effects and transitions are MLT services that the media engine attaches, so they reach the rendered file; audio effects run in the audio engine. Rendering into a media file runs in a separate render process, the same program started with `--render`, which renders a saved snapshot of the project; the app refuses missing media and replaces the output file in one step. Renders can queue.
- Modules include one another only in the directions `docs/architecture.md` writes down. `tools/check_includes.py` enforces them in CI; a new folder fails it until its directions are written down.
- Open standards and later parts get their room in the project file and the core's interfaces from the start, and their code when their work starts: OpenTimelineIO first. Adding one fills its room and never reshapes the foundation.

### Working with agents

- The user and agents work on the same project at once. The running app, with a window or headless, is the only process that edits a project, and holds a lock on it. Every command, from the user or an agent, runs through its one queue into one undo history, with an agent's steps labeled, and each side gets an event for every change.
- An agent's command names the revision it saw; the app refuses it if what it touches has changed since. The app itself enforces the user's agreement to destructive calls, for every caller that is not the user.

### AI services

- Mikser Studio runs no AI models itself and ships none. It connects to the AI services the user runs, local first, through connectors: one per shared, open API (`docs/stack.md` lists them), in Lua on network job kinds in C++. Callers ask for a capability (chat, transcription, images), not a connector.
- Keys for AI services live in the system's keychain, through QtKeychain; an environment variable, such as `OPENAI_API_KEY`, overrides it, and where no keychain exists, keys come from environment variables only. A key is never written to a file.

### Portability

- Windows and Ubuntu 26.04 are both built and tested in CI, with sanitizers on Linux, and every check runs in it.
- Platform-specific code lives only in its own module, behind a small interface. The data folder comes from `QStandardPaths`, resolved in one module, never built by hand. Qt's public modules only; a private one comes in only with a measured need.
- On Windows, `mikser-studio.exe` is a window program in every build, debug too, and no console copy of it is built. MCP mode and the render process use the standard streams they inherit; `--help` and option errors go to those, else to the console of the program that started it, as `docs/architecture.md` describes.

### Ease of use

- A new user gets from download to a first cut without reading docs, editing files or using a terminal, through sensible defaults.
- The interface stays simple and accessible. The window, menus, dialogs and docking are Qt Widgets; the timeline and the forms drawn from schemas are Qt Quick; one theme serves both. Docking is Qt's own `QDockWidget`, behind an interface of the app's own: every panel can be moved, docked and undocked, and the window's arrangement is saved as a workspace. The monitor is the simplest surface that plays without tearing, drawn inside the window. The window is built hidden and shown once; before the interface is built on it, a one-day spike on a real screen confirms there is no blink.
- Writing a connector or a plugin is documented for non-programmers, with the feature, not after.

## Tooling

- C++23, built with CMake 4.2 or newer, its presets and Ninja 1.13 or newer: GCC 15 or newer on Ubuntu 26.04, and on Windows MSYS2's UCRT64 GCC. MSYS2's UCRT64 packages are pinned to exact versions in `tools/msys2-packages.txt`, which CI installs exactly; the list is refreshed only on purpose, before each release, in a commit of its own, and a new library joins it with the module that uses it. Lua 5.4. clang-format and clang-tidy come from Clang 21 or newer; CI runs clang-format with the pinned MSYS2 Clang, whose formatting is the one that counts. The libraries' minimum versions are in `docs/stack.md`.
- Python 3.13 for the repository's own tools in `tools/`, which never ship, in a plain `venv` in `.venv/` with `pip` (`.venv\Scripts\python -m pip install -e .[dev]`). `pyproject.toml` stays standard (PEP 621). Ruff lints and formats, mypy checks types, pytest runs the tests.
- Inno Setup 7 builds the Windows installer in CI from the pinned MSYS2 files, with `tools/installer.iss`, for the first release and not earlier; the license notices are generated at release time.

<!-- shared-start: the text up to shared-end is the same in every project; change it only where all projects change together. -->
- Mikser Studio’s own code builds with free compilers and tools, never MSVC or Visual Studio: build files, CI and docs offer no MSVC route, not even as an alternative. Prebuilt dependencies and tools, such as Inno Setup, may be built with any compiler, with the runtime they need. Where a free tool does the job, the docs suggest it rather than a proprietary one.
<!-- shared-end -->

- Before committing, run the checks from the repository root (`python` is the venv's, `.venv\Scripts\python`):
  - For any change to Python: `python -m ruff check`, `python -m ruff format --check` (`python -m ruff format` fixes it), `python -m mypy` and `python -m pytest`.
  - For any change: `python tools/check_spelling.py` and `python tools/check_terms.py`.
  - For any change to C++ or CMake, with MSYS2's UCRT64 `bin` folder first on `PATH`: `cmake --preset ci`, `cmake --build --preset ci` and `ctest --preset ci`; clang-format and clang-tidy as "Windows C++ checks" in `docs/development.md` gives them; and `python tools/check_includes.py`, which a new folder in `src/` or `tests/` needs too.
  - For a change to `tools/msys2-packages.txt`: `python tools/msys2_packages.py check` and `python tools/licenses.py`.
  - The Lua checks (StyLua, luacheck and Lua 5.4's `luac -p`) come with the first Lua file; their commands are added here and in `docs/development.md` with them.
  - For changes that touch Linux (platform code, paths, packaging, the Linux CI jobs): the Linux checks in WSL, as "Linux checks on Windows (WSL)" in `docs/development.md` lists them.
  - The end-to-end tests are not needed before each commit: CI runs them.

<!-- shared-start: the text up to shared-end is the same in every project; change it only where all projects change together. -->
- Branches: `main` is stable, work happens on `dev`, changes reach `main` through pull requests.
<!-- shared-end -->
