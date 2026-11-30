# Architecture

## Goal

Mikser Studio is a multimedia studio that the user shares with AI agents. The user edits in the window while an agent edits the same project through the local API, and each sees the other's changes as they happen. Video comes first; sound and music editing grow to the level of a music studio. The first version imports, cuts and renders video with its sound, through the interface and through the local API, and an end-to-end test drives all of it through the API.

This page describes the design that the code follows. What Mikser Studio is built with, and why, is in [stack.md](stack.md); this page links to its rows instead of repeating them.

Its main ideas:

- **Everything is a command.** The interface, the local API, MCP mode and plugins run the same commands, described by JSON Schema, through one queue.
- **One app holds a project.** The running app, with a window or without one, holds the project lock and is the only process that changes the project.
- **Snapshots, not shared state.** The project is an immutable snapshot. A command makes a new one; every other part reads whole snapshots on its own thread.
- **The engines stay inside their modules.** MLT is used only inside the media engine, PortAudio only inside the audio engine, Lua only inside the plugin host.
- **Room before code.** Every planned part has its place in the project file and in the core's interfaces on this page, and its code when its work starts.

## Principles

1. **The main thread never waits.** It runs the interface and the command queue. It never touches the file system, opens or probes a media file, decodes, builds the video graph or waits on another thread; that work is a job or belongs to the engines' threads. A stalled interface is a bug, whatever the cause.
2. **A command is the only way to change something.** The project, playback, panels and settings change only through commands, so an agent can do what the user does, and a test can drive what the user sees.
3. **Readers get copies or immutable data.** Other threads get project snapshots, which never change, or copies of values. Nothing crosses threads but immutable data, copies, atomics and the audio engine's lock-free rings.
4. **Every part runs without the window.** The core, the engines, rendering and the local API run in tests, headless runs and the render process as they are. The interface is a client of commands, like an agent.
5. **The app decides for the user only what the user agreed to.** Agreement to a destructive call comes from the user, never from a caller that is not the user, and the app checks it itself.
6. **Contracts come from the cases that exist.** The room for later parts is data on this page and in the file's structure, never unused code.

## Processes and threads

```
 Started by an agent's MCP client  The app (one per instance)                          Child processes
┌──────────────────┐ stdio   ┌────────────────────────────────────────────────────┐
│ mikser-studio    │ JSON-RPC│ Interface (Qt Widgets + Qt Quick)  ◄── events ──┐  │
│   --mcp          │◄───────►│      │ commands                                 │  │
│ (MCP mode)       │         │      ▼                                          │  │   ┌────────────────────┐
└────────┬─────────┘         │ Command queue ── new snapshot ──► Undo, Events ─┘  │   │ mikser-studio      │
         │ HTTP, 127.0.0.1   │      ▲ commands          │ snapshot                │──►│   --render <job>   │
         └──────────────────►│ Local API                ▼                         │   │ (render process)   │
  scripts, tests ───────────►│ (Qt HttpServer)    Media engine ◄──► Audio engine  │   └────────────────────┘
                             │                    (MLT threads)     (real-time)   │   later: VST3 host
                             └────────────────────────────────────────────────────┘
```

### Processes

All of them are the one program, `mikser-studio`, except the VST3 host. Every process that an instance starts belongs to the same instance, so Mikser Studio Dev never reaches the installed app's files. The render process and the app that MCP mode starts are the same program, so they are the same instance; they inherit the environment, so an E2E run's children stay E2E. The VST3 host is told its instance when its work starts.

| Process | Started by | What it does |
|---|---|---|
| The app, with a window | the user | Holds one project and its project lock, runs the command queue, the engines and the local API, and shows the interface. |
| The app, headless (`--headless`) | the user, a script, a test or MCP mode | The same app without the interface: Qt Core's event loop, no window, and the same commands, engines and local API. |
| MCP mode (`--mcp`) | the agent's MCP client | A client of the local API over stdio. It holds no project and runs no command queue; it starts the app, detached from itself, when none runs. |
| The render process (`--render <job folder>`) | the app, for each render | Renders a saved snapshot of the project into a media file with the same engines, and reports over stdio. Holds no project lock and serves no API. |
| The VST3 host (later, with VST3 plugins) | the audio engine: one that the VST3 plugins share, and one more for each VST3 plugin the user runs alone | Runs VST3 plugins apart from the app, so a crash in one can't take the app down. Its program name and its folder are chosen when its work starts. |

One app runs per instance: a second start of the same instance hands its files to the running app and ends. The app holds one project at a time; opening another closes the current one first, asking about unsaved changes.

On Windows, `mikser-studio.exe` is a window program in every build, debug too, so a start from the desktop opens no console, and no console copy of it is built. MCP mode and the render process read and write the standard streams they inherit, the pipes of the program that started them. `--help` and option errors go to the standard streams the program inherits; when it inherits none, to the console of the program that started it, which it attaches to (`AttachConsole(ATTACH_PARENT_PROCESS)`) and leaves once it has written; when that has none either, nowhere. An error that stops the start, with nowhere to write it, is shown in a message box. A console program that the app starts, such as an MCP server over stdio, starts with no window of its own (`CREATE_NO_WINDOW`) and pipes for its streams. This code is in `src/platform/`. An option error ends the program with exit code 2, and an error that stops the start with 1.

### Options

Each command-line option is short and says what it does. One parser in `src/app/` reads them.

| Option | What it does | Passed by |
|---|---|---|
| `--help` | Lists the options in this table and what each does, then ends. | the user |
| `--mcp` | Runs MCP mode over stdio. | the agent's MCP client, from its settings |
| `--headless` | Runs the app without the interface. | the user, a script, a test, or MCP mode when the system has no display |
| `--unattended` | No one is there to ask: destructive calls from callers other than the user run as agreed, and the log records each one (see [Agreement to destructive calls](#agreement-to-destructive-calls)). | the user, for an unattended run; never MCP mode |
| `--no-plugins` | Loads no plugins (later, with the plugin host). | the user |
| `--port <number>` | Serves the local API on this port instead of one the system chooses. | the user, a script or a test |

One option is internal: the app passes it only to its own child process.

| Option | What it does | Passed by |
|---|---|---|
| `--render <job folder>` | Runs the render process for one job (see [Rendering](#rendering)). | the app only |

### Threads in the app

| Thread | Holds | May block on |
|---|---|---|
| Main | The interface, the command queue, the current snapshot, undo, events, the job list | Nothing: no file, no decoding, no waiting on another thread |
| Workers (a thread pool) | Job work: resolving and checking paths, probing, thumbnails, waveforms, loudness analysis, reading and writing the project file | Files and libraries, never the main thread |
| Media engine | The picture's MLT objects in the current playback set: the video graph, seeking, decoding ahead into the frame queue. It builds each new playback set. | MLT and files; MLT's own decoding threads sit under it |
| Audio readers | One per audio track in each playback set, each with MLT objects of its own: the track's decoded samples, read ahead of the play position into the track's ring | MLT and files; a full ring makes it wait |
| Audio | The PortAudio callback: runs the audio graph over the rings | Nothing at all (see [The audio engine](#the-audio-engine)) |
| Local API | Qt HttpServer's HTTP connections | Its sockets; a call waits for its answer from the queue, never the queue for it |
| Network (later, with connectors) | The network job kinds and their `QNetworkAccessManager` | Sockets, so a busy interface never stalls a stream |
| Plugins (later) | One thread per Lua plugin, with its own Lua state; each command it serves runs in a coroutine of its own | Only its own Lua code, under a run limit |

Every MLT object is used by exactly one thread: the media engine's thread owns the video graph, and each audio reader owns its track's MLT objects.

### How they talk

- **Into the main thread:** calls are posted to its event loop (`QMetaObject::invokeMethod`, queued), carrying copies. The local API posts a command call; a job posts its progress and its result; the engines post problems.
- **Out of the main thread:** a new snapshot is handed out as `std::shared_ptr<const ProjectSnapshot>`, which any thread may keep and read. Events go to off-thread listeners through bounded inboxes, which merge state events a slow listener has not read yet.
- **Into the audio thread:** an immutable playback set, published through an atomic pointer and taken at a block boundary (see [Handing over a rebuild](#handing-over-a-rebuild)); the playback commands, and later parameter changes, through a lock-free ring with one writer, the media engine's thread, which forwards them from the main thread with their generation number. Old playback sets come back through a second ring and are freed off the audio thread.
- **Out of the audio thread:** the play position (a sample count with its output time), the meters and the underrun count, as atomics and a snapshot guarded by a sequence counter, which any number of threads read, the media engine and the interface among them.
- **Between processes:** JSON over HTTP on 127.0.0.1 (the local API), JSON-RPC over stdio (MCP mode), JSON lines over stdio (the render process). The VST3 host's channels are designed with it.

## The core

The core is two modules on Qt Core, with jsoncons in `core` for JSON Schema: `core`, the machinery of commands, events, jobs and agreement, and `project`, the project model, its file, undo and the commands that edit it. Neither knows about windows, playback or MLT. On this page "the core" means these two modules together; `core`, in code font, means the first one.

### Commands

A command is a command spec and a handler. The command spec is data that the local API serves as it is; the handler is C++ in the module the command belongs to, registered by that module. A command that a plugin serves has its handler in the plugin host (see [The queue and the call context](#the-queue-and-the-call-context)).

| Command spec field | What it holds |
|---|---|
| `id` | The command's name: lowercase words with underscores, in dotted parts, such as `timeline.split_clip`. At most 64 characters. It is also its MCP tool name. |
| `title`, `description` | What the interface shows and what an agent reads to choose the command. |
| `params` | The JSON Schema of the params object. |
| `result` | The JSON Schema of the result. Every command has one, and the tests check each result against it. For a command that starts a job, it describes the job's result, which the call's answer wraps (see [The local API](#the-local-api)). |
| `changes` | `nothing` (it only reads), `project` (it changes the project and is undoable: its change lands as one step, `edit.batch`'s as one step per call; `edit.undo` and `edit.redo` move along the history and make none), `state` (the app's state outside the project: the open project, playback, panels, selection, settings; not undoable), or `files` (files outside the project, such as a rendered file or the saved project file; not undoable). |
| `job` | Whether it starts a job. |
| `agreement` | `never`, `always`, or `ask`: the handler says per call whether the call would destroy work that undo can't bring back, and what. |
| `permission` | What the caller needs: `project.read`, `project.write`, `files`, `network`, `interface`. |
| `capability` | The capability the command provides, such as `chat` (later, with connectors). |
| `hints` | `idempotent` and `openWorld`, for MCP. `readOnlyHint` comes from `changes` being `nothing`, and `destructiveHint` from `agreement`. |

Registration refuses a command spec with a malformed or repeated id, a schema that is not valid JSON Schema 2020-12 or uses a keyword that 2020-12 doesn't define, or `agreement` on a command whose `changes` is `nothing`. Schemas follow JSON Schema's 2020-12 draft as published, and `core` checks params and results against them with jsoncons, a library that supports that draft, with format checking on ([stack.md](stack.md#foundations)). jsoncons is used only inside `core`, behind its own interface. Interface details are not in the command spec: shortcuts live in the keymap, and menu placement in the interface's menu table. Each command can also say when it is available (no project open, the media engine did not start), which the interface uses to gray out menu items and which a call answers with `not_available`.

Errors are `std::expected` values inside the app, and on the wire `{"error": {"code", "message", "detail"}}`. The message says what happened, then what to do, in the user's terms. `detail` is for programs: the JSON pointer of a bad param, the ids that changed, the agreement to ask for. Tests and agents read `code` and `detail`, never the English.

| Code | Meaning |
|---|---|
| `unknown_command` | No command has this id. |
| `invalid_params` | The params don't match the schema, or a call that must name a revision or a step names none. |
| `not_found` | An object the params name does not exist and never did since the caller's revision. |
| `not_available` | The command can't run now: no project is open, or the media engine did not start. |
| `conflict` | The change would break a rule of the model, such as two clips overlapping on a track, or an undo or a redo names a step other than the one it would act on. |
| `stale_revision` | Something the call touches changed, or was removed, after the revision the caller saw. |
| `needs_agreement` | The call would destroy work; the user must agree first. |
| `permission_denied` | The caller lacks the permission. |
| `canceled` | The call or its job was canceled. |
| `failed` | Anything else. |

### The first version's commands

| Commands | `changes` | `job` | `agreement` | What they do |
|---|---|---|---|---|
| `project.new`, `project.open` | `state` | `project.open` only | `ask` | Close the open project, asking when it has unsaved changes, and make or load one. |
| `project.save`, `project.save_as` | `files` | yes | `project.save_as` only: `ask` | Write the project file; save as asks before replacing a file. |
| `project.close` | `state` | no | `ask` | Close the project. |
| `project.get` | `nothing` | no | `never` | The snapshot as JSON, its revision and the media status map. |
| `media.import` | `project` | yes | `never` | Probe files and add them as media items. |
| `timeline.add_clip`, `timeline.move_clip`, `timeline.trim_clip`, `timeline.split_clip` | `project` | no | `never` | Place, move, trim and split clips, keeping link groups in step. |
| `timeline.remove_clips`, `timeline.remove_range` | `project` | no | `never` | Remove clips, or a range across tracks, with or without `ripple`. |
| `edit.batch`, `edit.undo`, `edit.redo` | `project` | no | `never` | A list of edits run all or nothing; undo and redo of the top step, or of the whole group with `group: true` (see [Undo and batches](#undo-and-batches)). |
| `selection.get`, `selection.set` | `nothing`, `state` | no | `never` | The interface's selection. |
| `playback.play`, `playback.pause`, `playback.seek` | `state` | no | `never` | The transport. |
| `panel.open`, `workspace.save`, `workspace.load` | `state` | no | `never` | Arrange the window. |
| `render.start` | `files` | yes | `ask` | Render the project into a media file (see [Rendering](#rendering)). |
| `render.presets` | `nothing` | no | `never` | The render presets. |
| `job.list`, `job.get`, `job.cancel` | `nothing`, `nothing`, `state` | no | `never` | The jobs. |
| `app.quit` | `state` | no | `ask` | Quit, asking when the project has unsaved changes. |

In a headless app, the interface's commands (`selection.get`, `selection.set`, `panel.open`, `workspace.save`, `workspace.load`) are listed and answer `not_available`. The commands of later parts on this page are examples until their work starts.

### The queue and the call context

Every caller uses one entry point: it submits a call (command id, params, call context) and gets its answer later. The interface uses it too. Calls run one at a time on the main thread, in the order they arrive. There are no locks held across calls and no nested event loops. A handler is one of two kinds:

- **A C++ handler** is synchronous. It reads the current snapshot and the params and returns `std::expected<Outcome, Error>` without blocking; the outcome holds the result and, for a command whose `changes` is `project`, a proposed change. A C++ handler that builds on other commands calls their C++ functions directly, on the same working copy, as `edit.batch` does: no queue and no second revision check. A command that changes the project lands as one undo step; `edit.batch` lands as one step per call in it, and `edit.undo` and `edit.redo` make none. Work that takes time is a job.
- **A command that a plugin serves** is always a job command: the call answers with its job, and the plugin's thread runs the command in a coroutine of its own. Every call the plugin makes while serving it is a new call through the queue, whose origins grow by the plugin. A plugin that calls a command it serves itself gets that call in another coroutine while the first waits. A chain of origins is at most 16 long; a longer one is refused with `failed`.

**The seam between `core` and `project`.** `core` knows a proposed change only as an opaque value. It declares `ProjectCommitter`, an interface with `check(change, context)`, the revision check of [Revisions](#revisions), and `commit(change, context)`, which makes the change's undo steps, each with its label, and the events. `project` implements it, its handlers read the current snapshot from the project's own holder, and `src/app/` wires them. The queue knows only that a change was proposed, checked and committed; snapshots, revisions, undo and the diff stay in `project`. Commands whose `changes` is `state` or `files` commit nothing through it.

The call context carries:

- **The origins:** a chain of typed callers, the first being the one who started it: `user` (the interface), `api:<client>`, `mcp:<client>`, `plugin:<id>`, `app` (the app's own work). A local API caller names itself in the `Mikser-Studio-Client` header and gets `api:<name>`, or `api:unknown` without it; MCP mode sends `mcp:<name>`, with the name its MCP client gave when it connected, and that client's title, when it gave one, for the interface to show. An origin labels undo steps, events and jobs; it is not a credential. The **caller** is the last origin of the chain: the rules on this page about naming a revision, naming a step and agreement are about the caller. The **author** is the first origin, which a step's group belongs to (see [Undo and batches](#undo-and-batches)). The app's own work (`app`) never changes the project: a job's result is applied with its starter's origins.
- **The permissions:** the intersection of every caller's along the chain, so a plugin called by an agent can do only what both may do. The local API's callers get `project.read`, `project.write` and `files`; `network` only through capabilities, never directly.
- **The revision** the caller saw. Every call from a caller other than `user` and `app` to a command whose `changes` is `project` names one; a call without it is refused with `invalid_params`.
- **The agreement**, when the user gave one for exactly this call. A call that a plugin makes never inherits it.

A job's result is applied by a queued call with the starting call's origins and the revision of the snapshot the job read, under the same rule as any other call (see [Revisions](#revisions)), so it lands as one step on top: in the starter's group when the starter's steps are on top, or in a new group of the starter's. A result planned against a clip that has changed since is refused: the job fails with `stale_revision` and its `detail`, and what it made in the cache is kept for a retry. A result that only adds new objects, such as an import's media item, touches nothing that can be newer, so it always applies.

### Events

The app publishes an event for every change. Each event has:

```json
{"seq": 1207, "run": "run-5b1e9c40a2d7f813", "type": "project.changed", "origins": ["mcp:example-agent"],
 "revision": 43, "state": false, "payload": {"added": [], "changed": ["clip-0f3a91c4e27b5d08"], "removed": []}}
```

`seq` grows by one per event while the app runs, and `run` changes with each start of the app, so a client sees a restart. Events marked `state` may be merged when a listener is behind. The app keeps the recent events in a bounded ring; a client asks for the events after `seq` N, and when N is older than the ring, it is told to read the state again.

| Type | Published when | `state` |
|---|---|---|
| `project.opened`, `project.closed`, `project.saved` | The open project changes or is saved. | no |
| `project.changed` | A command, a batch, an undo, a redo or a job's result changed the project: one event for each, however many steps it made or took back. Its payload has the ids added, changed and removed, worked out by comparing the two snapshots. | no |
| `undo.changed` | The history changed. Its payload has the top step's id, label, origins and batch id, the top group's author and number of steps, the id of the step that redo would bring back next, the next redo group's author and number of steps, and whether the project is clean. | no |
| `media.status_changed` | The app found a media file missing, changed or back. | no |
| `command.finished` | A call ended, with its command, its origins and its error code if any. | no |
| `job.started`, `job.finished` | A job started, or ended as `finished`, `failed` or `canceled`. | no |
| `job.progress` | A job's progress, at most every 100 ms. | yes |
| `playback.changed` | The transport or the play position changed. | yes |
| `selection.changed` | The interface's selection changed. | no |
| `agreement.asked`, `agreement.answered` | A pending agreement was recorded or answered. | no |
| `commands.changed` | The list of commands changed. | no |

A command that changes the project publishes `project.changed`, then `undo.changed`, then `command.finished`; a batch publishes each of them once. A job command's `command.finished` comes when its call answers, with its result or with its job. The queued call that applies a job's result publishes `project.changed`, `undo.changed` and then the job's `job.finished`, but no `command.finished` of its own.

### Jobs

A job is work that takes time: probing, analysis, rendering, and later network calls and AI runs. A job has an id, a kind, a title, a lane, the starter's origins, a parent, a state (`queued`, `running`, `finished`, `failed`, `canceled`) and progress.

- **Lanes:** one job at a time per lane, lanes side by side. Fixed lanes are `probe`, `analysis` and `render`. Every job that runs a local AI model takes the `gpu` lane, whoever started it, so two connectors never load two models on one GPU. A plugin's own lanes carry its id.
- **Work:** one helper runs a job's work on a worker thread with a cancel token, and posts progress and the result back to the main thread, which alone applies the result and ends the job.
- **Cancel:** cooperative, through the token. Canceling a job cancels its children. Callers may cancel their own jobs; canceling another's needs `project.write`.

### Undo and batches

Undo stores states, not the steps that made them. A step has an id, a label ("Split clip"), the origins, the batch's id when a batch made it, and the snapshots before and after. Undo puts the before snapshot back and redo the after one, and both publish `project.changed` worked out from the two snapshots, so undo can't fail halfway or leave a state no command made. Snapshots share every object a step did not change, so a step costs only what it changed.

Every change to the snapshot is undoable. What the app finds out about files (present, missing, changed) is not in the snapshot but in a media status map beside it, which the interface and `project.get` read, so an unrelated undo never wipes it. The clean point is a position in the history, the step on top when the project was saved, so undoing back to it leaves the project clean.

- **One history for everyone.** The history is one linear list of at most 1,000 steps. Every change lands on top of it, whoever made it, and every edit is its own step, an agent's as well as the user's: each move, trim, split and removal. A new step drops the steps that redo would have brought back, whoever made the new step. When the history is full, whole steps drop from the bottom, oldest first; a project whose clean point dropped is not clean until it is saved.
- **Groups by author.** Consecutive steps by the same author form a group. The author is the first origin of the call: `user`, `mcp:<client>`, `api:<client>` or `plugin:<id>`. A history may read: the user, 10 steps; `mcp:example-agent`, 5 steps; the user, 20 steps; `mcp:example-agent`, 15 steps. The history panel shows the groups, each with its steps, so the user sees whose edits Undo will take back.
- **Undo and redo.** `edit.undo` (Ctrl+Z) takes back the top step, whoever made it, and `edit.redo` brings back the last step taken back. With `group: true`, `edit.undo` takes back the whole top group, and `edit.redo` brings back the whole group that redo would bring back next, each as one change with one `project.changed`. Nothing below the top is taken back out of order: there is no selective revert.
- **Naming the step.** Every call to `edit.undo` and `edit.redo` names the step it means, `{"step": "<id>"}`, a required param, with an id that `undo.changed` carries: for `edit.undo` the top step, for `edit.redo` the step that redo would bring back next, with or without `group`. A call that names another step is refused with `conflict`, so a step or a group that grew since the caller read the history is never taken back unseen. The interface sends the id from the last `undo.changed` it drew; on `conflict` it redraws the history, changes nothing and shows a short message in the status bar.

A list of edits that must apply together is one command, `edit.batch`: a label and a list of calls, run in one queue slot against a working copy of the snapshot, with one revision check. A later call can use what an earlier one made through a reference: a param whose value is `{"$result": "/0/clipIds/1"}` takes the value at that JSON pointer in the list of earlier calls' results. When any call fails, nothing changes and the error names the call's index. When all succeed, the batch lands as one step per call, each labeled by its command ("Split clip", "Remove range"), all in its author's group; the steps share the batch's id. The batch publishes one `project.changed` for all its steps. A batch is all or nothing only when it is applied: in the history its steps are ordinary steps, which undo takes back one at a time or with their whole group. A batch holds only commands that change the project and start no job, and never `edit.batch`, `edit.undo` or `edit.redo`; a batch that holds one is refused with `invalid_params`, naming its index. A batch with more calls than the history's limit is refused with `invalid_params` too. There are no open groups that a caller holds across calls.

### Revisions

The project's revision grows by one with every change the queue commits, undo and redo included; a batch, or an undo or a redo of a whole group, is one change. Beside the snapshots, `project` keeps a revision map: for every id that has been in the project (the timeline, a track, a clip, a media item, a marker), the revision that last added, changed or removed it. Undo and redo update it from their diff like any other change, so a restored object gets the new revision, not its old one. A container's revision covers only its own fields: adding, removing or trimming a clip doesn't change its track's. The map lives in memory, not in the file.

A call that names a revision is refused when anything it touches changed since:

```
seen    = call.revision
next    = handler(current, params)                 // a new snapshot, or an error
touched = ids named in params ∪ ids that differ between current and next
newer   = { id in touched : revisions[id] > seen }
if newer is not empty: refuse stale_revision, detail {changed, removed, revision: current.revision}
else: commit next, as one undo step, or one per call of a batch
```

A named id that no longer exists gets `stale_revision`, with the id in `removed`, when the map shows it was removed after `seen`, and `not_found` otherwise. Two edits that collide without touching one object, such as two clips placed in one gap, are caught by the model's rules and answered with `conflict`.

So an agent that trims a clip while the user moves another goes through, even on the same track, and one that trims a clip the user just moved is refused, reads what changed (the events after its last `seq`) and tries again. The user's own calls carry no revision: the user acts on what the window shows.

### Agreement to destructive calls

A call that would destroy work that undo can't bring back (closing with unsaved changes, overwriting a file, deleting a file) needs the user's agreement. Dropping the steps that redo would bring back is not destructive and needs none: those steps were already taken back. The app enforces agreement for every caller that is not the user:

1. The handler, or the first check of the command's job, finds that the call is destructive and says what would be lost, with a fingerprint of it: the output file's identity for a render, the undo position for closing. For the user's own call, the interface asks as editors do, with buttons that name what they do: **Save**, **Do not save** and **Cancel** for unsaved changes, **Replace** and **Cancel** for overwriting a file; it saves first when the user picks **Save**, then runs the command again with the agreement. **Allow** and **Deny** answer only a caller that is not the user.
2. For any other caller, the app records a pending agreement: an id, the command, a digest of its params, the fingerprint, the caller, the question and an expiry of five minutes. The call answers `needs_agreement`, with the agreement's id and question in `detail`; `agreement.asked` is published, and the window shows the question with the caller's name, with **Allow** and **Deny**.
3. Who may answer depends on who asked:
   - **MCP mode:** its call's answer also carries a one-time nonce, in a response header that MCP mode never puts into a tool result. MCP mode turns the question into an MCP elicitation, a form with the question and one yes-or-no field that the agent's MCP client shows to the user, and passes the answer with the nonce to `POST /v1/agreements/<id>`. A client without elicitation gets an error that tells the agent to ask the user to answer in the window.
   - **Any other caller** (`api:<client>`, `plugin:<id>`): only the window answers.
4. The app takes an answer once, before the expiry, and only while the params' digest and the fingerprint still match; edits elsewhere in the project don't matter. On `allow` it runs the command with the user as the one who agreed. The agreement is never a param, so an agent can't set it through a tool.
5. A headless app has no window, so it refuses destructive calls from other callers unless MCP elicitation answers. The user may start the app with `--unattended` when no one is there to ask: destructive calls from other callers then run as agreed, and the log records each one. MCP mode never passes that option when it starts the app.

The agreement guards against an agent's mistakes. A program that runs as the user can still pretend to be MCP mode, as it could drive the mouse; the discovery file is readable only by the user's account.

## The local API and MCP mode

### The local API

The local API is HTTP on 127.0.0.1, served by Qt HttpServer, with no route per feature:

| Route | What it does |
|---|---|
| `GET /v1/health` | Without the session token, answers only that the app is up. With it, also the app's process id, instance and `run`, so a client knows it reached the app the discovery file names. |
| `GET /v1/commands`, `GET /v1/commands/<id>` | The command specs. |
| `POST /v1/commands/<id>` | Runs a command: `{"params": {…}, "revision": 42}`. Answers `200` with `{"result": …, "revision": 43}`. A job command answers `200` with `{"job": {"id", "state"}, "result": …, "revision": 43}` when its result was applied within the timeout, and `202` with `{"job": {"id", "state"}}` otherwise. Errors come with their HTTP status. |
| `GET /v1/events?since=<seq>` | The events after `seq`, as server-sent events over HTTP, not a WebSocket. |
| `POST /v1/agreements/<id>` | The user's answer to an agreement MCP mode asked for: `{"answer": "allow" \| "deny", "nonce": "…"}`. It answers as the command's call would. |

Every request carries `Authorization: Bearer <token>`, except a `health` request that asks only whether the app is up. The session token is 32 random bytes, compared in constant time and never logged. A request with an `Origin` header, or a `Host` other than the API's own address, is refused, so a web page can't reach the API. A call waits at most 20 seconds, the one timeout that `src/api/` defines for the local API and MCP mode; then a job command answers with its job, and the job goes on. A command that starts no job answers well within it, since its handler never blocks. An HTTP connection closed before the answer cancels the call if it has not started.

### MCP mode

MCP mode speaks the MCP protocol to the agent's MCP client over stdio and is a client of the local API, in the same program, with no project state of its own:

- **Finding the app:** it reads the instance's discovery file (see [Files and data](#files-and-data)) and checks, through `GET /v1/health` with the session token, that the app answering is the one the file names.
- **Starting the app** when none answers: with its window when the system has a display, so the user sees the agent's edits, and with `--headless` when it has none. The app starts detached from MCP mode (on Windows outside its job object where the job allows it, and in a new process group; on Linux in a new session), with its standard streams on the null device, so the client ending MCP mode never ends the app, and nothing the app prints reaches the MCP stream. MCP mode then waits, up to the timeout, for the discovery file and a health answer with the token, and fails with a message that says what to do when neither comes. Two MCP modes that start at once both follow the app that holds the single-instance lock; the other start hands over and ends.
- **Tools** are the command specs, under the same names: the input schema is the command's params, with a required `revision` for commands whose `changes` is `project`; the output schema is `result`, wrapped as the local API wraps it for job commands; the hints come from the command spec. It reads the list once, and again on `commands.changed`.
- **Job commands** answer with a job, which the agent follows through `job.get`, or MCP's task polling where the client offers it.
- **Resources,** and the events that make them stale, are declared by the app, never written into MCP mode.
- **A change in MCP never touches the core:** MCP mode includes only `core`, `platform` and `api` (see [Include directions](#include-directions)).

## How an agent cuts a video

The first version's slice. The user has `Interview.msproj` open in the window; the app holds its project lock, at revision 41.

1. **The agent's MCP client starts MCP mode.** Its settings name the program and `--mcp`. MCP mode reads the discovery file, finds the user's app and connects. With no app running, it would start one.
2. **The agent lists the tools.** MCP mode turns `GET /v1/commands` into the tool list. The agent reads the project with `project.get`, which answers the snapshot as JSON and revision 41.
3. **The agent imports a file.** It calls `media.import {"paths": ["<project folder>/footage/interview.mp4"]}` with revision 41, which goes to `POST /v1/commands/media.import` with the origin `mcp:example-agent`.
   - On the main thread, the handler checks the paths as text (absolute, no URL, no MLT service string) and starts a job on the `probe` lane.
   - On a worker, the job resolves the path and checks that it is local; the media opener opens the file with MLT's `avformat` service and probes it.
   - The result, a media item stored with its path relative to the project, `footage/interview.mp4`, is applied through the queue: one undo step, "Import “interview.mp4”", in the agent's group, and the events `project.changed`, `undo.changed` and `job.finished`, then `command.finished` as the call answers within the timeout.
   - The media panel shows the item. The answer carries the job, the media id and revision 42.
4. **The agent places it.** `timeline.add_clip` puts the video stream on V1 and the audio stream on A1, as a link group of two clips, in one step: revision 43. The media engine builds a new playback set from the snapshot, and the audio engine switches to it once its rings are ready. The timeline in the window shows both clips.
5. **The user edits too.** The user trims a title clip on V2: revision 44. The agent's next call still names revision 43; it touches only the interview's clips, none of which changed since, so it runs.
6. **The agent cuts.** One `edit.batch`, "Cut the pauses", splits the interview's clips at four points and removes two ranges with `ripple`: revision 45, with one `project.changed`. It lands as six steps, four "Split clip" and two "Remove range", sharing the batch's id. They form a new group of the agent's, because the user's trim at step 5 ended the agent's earlier group, so this group holds just the six. The user sees the timeline change at once and each cut in the history panel, and can take back the last cut with Undo, or the whole group from the history panel. Had the user moved an interview clip meanwhile, the batch would be refused with `stale_revision`, the clip's id in `detail`, and the agent would read the events since its last `seq` and plan again.
7. **The agent renders.** It calls `render.start {"path": "<project folder>/out/interview-cut.mp4", "preset": "h264-aac"}`. The job's first check finds every media file present and the output file existing, so the call answers `needs_agreement`. MCP mode asks the user through elicitation ("Replace “interview-cut.mp4”?"), the user says yes, and MCP mode sends `allow` with its nonce. The app runs the command: it writes the snapshot at revision 45 into the job's folder and starts the render process, which reports progress as JSON lines. The app publishes `job.progress`, and the window's job list shows the render with **Cancel**.
8. **The render ends.** The render process reports `finished`; the app replaces `interview-cut.mp4` with the rendered file in one step and publishes `job.finished`. The agent's call answers with the path, or, past the timeout, the agent sees the job finish through `job.get`.

**The end-to-end test** in `tests/e2e/` runs the same slice with no window. It starts the app headless as Mikser Studio E2E, in folders of its own, makes the project with `project.new`, and imports the test media. It drives steps 2 to 8 through MCP mode, speaking MCP over stdio as an agent's MCP client does, with elicitation, which it answers yes. The user's edit at step 5 is a second client of the local API, with its own revision, so the same rule is tested. It then checks the rendered file: its duration is the cut's length, the frame at a known time is the test media's frame for that time, and the sound at that time is the test media's tone. It ends the app with `app.quit`.

## The project file

### The model

A project is one `.msproj` file: JSON, with a format version, close to OpenTimelineIO's model so that cuts, clips, markers and time round-trip through it.

| Object | Holds |
|---|---|
| Project | Its id, the format version, its media, its timelines and the id of its main timeline, and `metadata`. |
| Media item | An id, a name, its kind (`video`, `audio`, `image`), its reference (the file's path relative to the project, and the file's identity: size and modification time, so a changed file is noticed), its range (the start is the file's embedded timecode, or 0 when it has none), and its streams as probed: each with its index and kind, and rate, size, rotation and color tags for video, or channels and sample rate for audio. A missing file keeps all of it. |
| Timeline | An id, a name, its rate, sample rate and frame size, its start time, its tracks in order (the first is at the bottom), and its markers. The first version has one timeline, the main one, and commands act on it. |
| Track | An id, a kind (`video`, `audio`), a display name ("V1") that carries no meaning, `enabled`, an optional color, its clips and its markers. |
| Clip | An id, an optional name, `enabled`, an optional color, its place on the track (`at`), its source (a media item, the stream it plays and the range it uses), the link group it belongs to, its effects and its markers. |
| Marker | An id, a name, a range, a color and a comment. A clip's markers are in the clip's source time, so they stay with the picture through trims; a track's and the timeline's are in timeline time. |

Colors of clips, tracks and markers are OpenTimelineIO's set, in lowercase: `pink`, `red`, `orange`, `yellow`, `green`, `cyan`, `blue`, `purple`, `magenta`, `black`, `white`.

The model's rules are checked before a change, never after: clips on one track don't overlap, measured by their length on the track; a source's range lies inside its source, where the source has a range; a link group holds clips of one media item, at most one per track; a clip plays a video stream on a video track and an audio stream on an audio track. A media item with picture and sound goes on the timeline as a link group of two clips; video tracks play no sound. The timeline commands keep a link group in step, all or nothing. Range edits (split, remove ranges, close gaps, ripple) are pure functions from a track's clips to the clips they leave, applied as one new snapshot.

**Time** is exact. Every time is a whole number at an integer rational rate, `{"value": 1001, "rate": [30000, 1001]}`, and every range is a start and a duration. Video clips are placed on the timeline's frame grid; audio clips on its frame grid or its sample grid (`[48000, 1]`). A clip's source range is at the rate of the stream it plays. A clip's length on the track is its source range's duration, on the grid the clip is placed on. Arithmetic across rates is exact, over a common denominator; where a value must land on a grid (MLT's frame numbers, OpenTimelineIO's floating-point times, a source at another rate than the timeline), it is rounded by one rule in one function. A clip's place is absolute, so moving a clip changes only that clip; gaps are what lies between clips, and are written as `Gap` items only when exporting to OpenTimelineIO.

**Ids** are opaque and stable, made once and never reused: a prefix such as `clip-` and 16 hex digits of a random 64-bit number. Import and paste give new ids to objects whose ids already exist in the project, and rewrite the references to them (link groups, and later transitions and automation targets). A track's name is display text only.

**Media paths** are stored relative to the project's folder, with `/` as separator; a path on another drive stays absolute. URLs, network shares and MLT service strings are refused. Save as rewrites the relative paths for the new folder.

### The file

```json
{
  "app": "mikser-studio",
  "version": 1,
  "id": "project-7c41d09a3be25f16",
  "main": "timeline-a10f2c4d8e6b9370",
  "media": [
    {
      "id": "media-2b9e51f07ac4d368", "name": "interview.mp4", "kind": "video",
      "reference": {"path": "footage/interview.mp4", "file": {"size": 734003200, "modified": "2026-11-02T09:14:00Z"}},
      "range": {"start": {"value": 0, "rate": [30000, 1001]}, "duration": {"value": 27027, "rate": [30000, 1001]}},
      "streams": [
        {"index": 0, "kind": "video", "rate": [30000, 1001], "size": [1920, 1080], "rotation": 0,
         "color": {"primaries": "bt709", "transfer": "bt709", "matrix": "bt709", "range": "limited"}},
        {"index": 1, "kind": "audio", "channels": 2, "sampleRate": 48000}
      ]
    }
  ],
  "timelines": [
    {
      "id": "timeline-a10f2c4d8e6b9370", "name": "Interview",
      "rate": [30000, 1001], "sampleRate": 48000, "size": [1920, 1080],
      "start": {"value": 0, "rate": [30000, 1001]},
      "tracks": [
        {"id": "track-5d0c7e19b2a4f683", "kind": "video", "name": "V1", "enabled": true, "markers": [], "clips": [
          {"id": "clip-0f3a91c4e27b5d08", "enabled": true, "link": "link-c3e2aa5b7d9f1046",
           "at": {"value": 0, "rate": [30000, 1001]},
           "source": {"media": "media-2b9e51f07ac4d368", "stream": 0,
                      "range": {"start": {"value": 3000, "rate": [30000, 1001]}, "duration": {"value": 9000, "rate": [30000, 1001]}}},
           "effects": [], "markers": []}
        ]},
        {"id": "track-91b4f0e6c2d7a835", "kind": "audio", "name": "A1", "enabled": true, "markers": [], "clips": [
          {"id": "clip-77e0d2a9f4c1b356", "enabled": true, "link": "link-c3e2aa5b7d9f1046",
           "at": {"value": 0, "rate": [48000, 1]},
           "source": {"media": "media-2b9e51f07ac4d368", "stream": 1,
                      "range": {"start": {"value": 4804800, "rate": [48000, 1]}, "duration": {"value": 14414400, "rate": [48000, 1]}}},
           "effects": [], "markers": []}
        ]}
      ],
      "markers": [
        {"id": "marker-e5a2039c7f1b4d62", "name": "Answer",
         "range": {"start": {"value": 150, "rate": [30000, 1001]}, "duration": {"value": 0, "rate": [30000, 1001]}},
         "color": "yellow", "comment": "Start of the answer"}
      ]
    }
  ],
  "metadata": {}
}
```

- **Version**: `version` is 1. Every change to the file's shape raises it, from the first one, before the first release too: a key added, changed or removed. A file from a newer version is refused with "This project was saved by a newer Mikser Studio. Update Mikser Studio to open it." Until the first release there are no migrations and no compatibility code: a file of an older version opens when the changes since only added optional keys, and is refused otherwise. After the first release, a change that older files need adapted for adds a migration to the runner.
- **What an app doesn't know**: every object may have a `metadata` object, which the app keeps as it is and writes back, and in which other programs keep their data under their own key. Any other field the app doesn't know is refused when the file is read, with the field's path in the message: since every added key raises the version, an unknown field at a known version means a damaged or hand-edited file.
- **Loading** is all or nothing: the file is read, checked against the model's rules and migrated on a worker, and the snapshot replaces the current one only when all of it is good.
- **Saving** writes a snapshot on a worker, through `QSaveFile`, so the file on disk is replaced in one step or not at all. Edits go on during the save; the clean point moves to the step that was on top when the snapshot was taken.
- **The project lock**: while a project is open, the app holds a `QLockFile` beside it, `Interview.msproj.lock`, with no stale time, recording the process, the host and the instance. A second app, of any instance, that opens the project finds the lock and says which app holds it. A lock from this host whose process is gone is taken over. A lock from another host is never taken over by itself: the app says which host and app hold it and since when, and the user may take it over, which is a destructive call that asks for agreement. On a network share the lock is the best the share allows. The render process and MCP mode never take it.

### Room for later parts

Each later part has its place in the file now, so adding it fills that place and never moves what is there. The keys below appear in a file when their code comes, each with a raise of the format version.

| Part | Where it goes | Shape |
|---|---|---|
| Effects (MLT, OpenFX, audio plugins) | `effects` on clips and tracks, in order | `{"id", "format": "mlt" \| "openfx" \| "app" \| "clap" \| "lv2" \| "vst3", "plugin": "<MLT service or the format's id>", "pluginVersion", "enabled", "params": {…}, "keyframes": {…}}`, or `"state"` instead of `params` (below). `mlt` and `openfx` go only on video clips and video tracks; the audio formats only on audio clips and on audio and MIDI tracks, where a track's `effects` are its mixer channel's inserts. `app` is the app's own instruments and effects. |
| Keyframes | `keyframes` on an effect | `{"<param>": [{"at": <time>, "value": …, "interpolation": "linear"}]}`. A param is in `params` or in `keyframes`, never both. On a clip's effect, `at` is in the clip's source time, so keyframes stay with the picture when the clip moves or is trimmed; on a track's effect, in timeline time. |
| Audio plugin state | `state` in an audio plugin slot | `clap`: `{"data": "<base64>"}`; `vst3`: `{"component": "<base64>", "controller": "<base64>"}`; `lv2`: `{"turtle": "<the state as lilv writes it>", "files": "<folder relative to the project>"}`. For these three the state is the truth, and there are no `params`. `pluginVersion` lets a reload notice a changed audio plugin before it gets the state. |
| Clip gain and fades | `gainDb`, `fadeIn`, `fadeOut` on a clip | `gainDb` a number; a fade `{"duration": <time>, "curve": "linear"}`. |
| Speed and freeze frames | `speed` and `freeze` on a clip | `speed` a rational `[num, den]` (absent means `[1, 1]`; negative plays in reverse); `freeze` `{"at": <source time>}`. A clip's length on the track becomes its source duration divided by its speed. Exported to OpenTimelineIO as `LinearTimeWarp` and `FreezeFrame`; the media engine builds them with MLT's `timewarp` service, not as an effect. |
| Transitions | `transitions` on a track | `{"id", "kind": "<transition type>", "from": <clip id> \| null, "to": <clip id> \| null, "inOffset": <time>, "outOffset": <time>, "params": {…}}`, where `null` is a gap (a fade from or to black or silence). The media engine maps video kinds to MLT services; on audio tracks the audio engine runs the crossfade. `kind` maps to OpenTimelineIO's `transition_type` (`SMPTE_Dissolve`), with the MLT service in metadata. |
| Nested timelines and generated sources | other forms of a clip's `source` | `{"timeline": <timeline id>, "range"}` (a nested timeline from `timelines`, exported as a nested OpenTimelineIO `Stack`); `{"generator": "color", "params": {…}}` (OpenTimelineIO's `GeneratorReference`); `{"text": "…"}` (a subtitle); `{"pattern": <id>}` and `{"notes": […]}` (MIDI). |
| Animations (Lottie) | media kind `animation` | A media item whose reference is a Lottie file, opened by the MLT service for it. |
| Other references | `reference` and `alternates` on a media item | An image sequence's reference is `{"sequence": {"pathPrefix", "suffix", "start", "padding", "rate"}}` instead of `path`. `alternates`, `{"<key>": <reference>}`, holds only references the user chooses to keep. Proxies are not in the file: they are cache entries keyed by media id and file identity, and playing them is a playback setting: rendering and exports use the original files. An OpenTimelineIO clip's own active reference key is kept in its metadata when it differs. |
| Mixer | `mixer` on audio and MIDI tracks; `mixer` on the timeline with `master` and `buses` | A channel is `{"gainDb", "pan" (−1 to 1), "mute", "solo", "output": <bus id> \| "master", "sends": [{"to": <bus id>, "amountDb", "preFader": false}]}`. A bus is a channel with an `id`, a `name` and its own `effects`; the master has `effects` and a `loudnessLufs` target. |
| MIDI tracks and patterns | track kind `midi`; `patterns` on the timeline | A clip's source holds `notes` or names a pattern; a note is `{"at": {"ticks": …}, "length": {"ticks": …}, "key", "velocity"}`. |
| Instruments | `instrument` on a MIDI track | An audio plugin slot, as in `effects`. |
| Automation | `automation` on a track | `{"target": {"object": <id>, "param": "<key>"}, "points": [{"at", "value", "curve"}]}`. The key is the MLT name, the CLAP or VST3 parameter id as a decimal string, or the LV2 symbol. Points are in timeline time, or in ticks on a beat track. A param that is automated is never keyframed; the commands that set keyframes and automation refuse the second. |
| Tempo map and musical time | `tempo` and `ppq` on the timeline; `timebase` on a track | Tempo points `{"at": {"ticks": …}, "bpm", "meter": [4, 4], "ramp": false}`; 960 ticks per quarter note; tick 0 is the timeline's start. A track with `timebase: "beats"` places its clips at `{"ticks": …}`. Musical time is always written as `{"ticks": …}`, so a reader sees the domain in the value. |
| Color management (OpenColorIO) | `colorSpace` on a media item; `color` on the project | `colorSpace` is the user's choice of OpenColorIO space; when it is absent, the space follows the probed tags, which stay in `streams`. The project's `color` is `{"config": "ocio://<built-in config>" \| "<path relative to the project>", "workingSpace": "<name>"}`. The output space belongs to render presets. |
| Subtitles | track kind `subtitles` | Clips whose source is `{"text": …}`. |
| OpenTimelineIO round trips | commands, such as `otio.export` (an example), not file keys | Mikser Studio's own data goes to OpenTimelineIO's `metadata["mikser-studio"]`; MIDI, the mixer, audio plugin slots, automation, tempo and subtitles travel only there. |

Each time keeps one canonical domain: clips in rational time, notes and automation inside a musical clip in ticks, and a beat track's clips in ticks. Only that value is stored, so a tempo change can't leave two copies that disagree. Video effects and transitions are MLT services that the media engine attaches; audio effects run in the audio engine.

## The media engine

The media engine (`src/engine/`) is the only module that uses MLT. It starts MLT once, at start-up; when MLT does not start, the app still runs, and commands that need it answer `not_available`.

- **Opening media safely.** One opener serves the probe, the timeline, analysis and rendering. It checks the path first (resolved, local, no network share, no URL, no MLT service string) before any library touches it, then opens it with an MLT service named for its kind: `avformat` for audio and video files, an image service for stills, `color` for solids, and later the service for Lottie animations. It never lets MLT's loader guess, so an MLT document can't be opened as media. Each user of a media item gets MLT objects of its own: the picture an `avformat` object with its sound off (`audio_index=-1`), and each audio reader one with its picture off (`video_index=-1`), as Kdenlive does.
- **The probe** is a job on the `probe` lane, on a worker. It reads the streams, the range with the embedded timecode, the nominal and average frame rates, size, aspect and rotation, the color tags and the audio streams, and stores them on the media item.
- **The timeline builder** is a pure function from a snapshot and an opener to a video graph, `TimelineBuilder::build(snapshot, opener)`, which returns the graph and the problems it met. It groups clips by track once, so it is linear in their number. Video tracks become MLT playlists with blanks for gaps, composited in a tractor (`qtblend`). Audio tracks are not in the video graph: each becomes a playlist of sound-only objects that its audio reader owns; MLT does not mix sound. A clip whose media can't be opened becomes a gap, and the problem names it. A cache of opened media, keyed by media id, file identity and user (the picture, or an audio reader's track), is passed in, so tests give a fake opener. The builder also writes the graph as MLT XML, for tests and diagnosis, never as a stored format.
- **Playback** is driven only by commands (`playback.play`, `playback.pause`, `playback.seek`), which change the app's state, not the project. The media engine decodes ahead into a frame queue keyed by timeline time and generation number. A seek, a speed change or a new playback set raises the generation number; frames and audio blocks carry it, so stale ones are dropped exactly. A frame carries its bit depth and color tags.
- **Picture follows sound.** The audio engine's clock is the master clock. The monitor shows the newest frame not later than the audible position minus the display's latency, and drops or repeats frames, never audio.
- **Thumbnails and waveforms** are jobs on the `analysis` lane: the opener's objects on a worker, written to the cache with Qt Gui's `QImage` for thumbnails and as peak files for waveforms.

### Handing over a rebuild

When a new snapshot arrives, the media engine's thread builds a new playback set from it, coalesced to the newest snapshot: the video graph, a new audio reader with a new ring for each audio track, and the audio graph from the audio engine's builder, all built off the audio thread. The new readers preroll from the current play position plus 200 ms into their rings. The audio thread switches to the new set at a block boundary, only once its rings hold the preroll, and plays the old set until then; the old set goes back through the free ring. Rings belong to a playback set, never to a graph alone, so no audio from an old graph plays under a new one. A seek takes the same path, with the clock held in the transport state `prerolling` until the rings are full. The whole set is rebuilt each time; patching it in place comes only when a measurement asks for it.

## The audio engine

The audio engine (`src/audio/`) plays all sound from the first version, through PortAudio, as [stack.md](stack.md#media-and-sound) chose. It is the only module that uses PortAudio, libebur128 and libsamplerate, and later RtMidi, libsndfile, FluidSynth, lilv and the CLAP headers.

- **The real-time callback** takes no lock, allocates nothing, does no file access or logging, makes no call into Qt or MLT, and never waits. It reads the current playback set through an atomic pointer at a block boundary, its commands from a lock-free ring, and its input from the tracks' rings.
- **Blocks:** the graph always runs in a fixed block of 64 samples, whatever the device's period or the encoder's request, and automation is evaluated per block, so playback and rendering compute the same samples. The callback runs as many blocks as its period needs and keeps the remainder in a buffer allocated before the stream starts.
- **The graph** is built off the audio thread from a snapshot: a node per audio track (its ring, gain, and whether it is enabled), the master, and the device. It is immutable once published. Later it holds buses with sends, effect chains, instrument nodes fed by MIDI events with sample offsets, and audio plugins; nodes run in dependency order, and the audio engine's own threads run independent ones side by side. Each node reports its latency, and parallel paths are delayed to the longest.
- **Clip audio** comes from MLT: the audio readers, which are the media engine's, read each audio track's samples as 32-bit float at the timeline's sample rate, ahead of the play position, into the track's ring. The audio engine defines the reader's interface and the media engine provides it, so the audio engine never includes MLT. A ring that runs dry plays silence and counts an underrun.
- **The device's rate:** the engine opens the device at the timeline's sample rate when it can. When the device runs at another rate, as WASAPI's shared mode does at the system mixer's rate, it converts once, at the master's output, with a libsamplerate converter whose state is allocated before the stream starts. The clock counts timeline samples, mapping the device's samples through the ratio. Rendering never converts.
- **The clock:** each callback publishes the play position at the start of its buffer and the time that buffer reaches the device (`outputBufferDacTime`). The audible position is worked out from those two and the stream's clock. With no device, or headless, a silent clock advances the same counter from a steady clock; tests give a clock they control.
- **Loudness** is measured with libebur128 off the audio thread, from a copy of the master's blocks, and published with the meters.
- **Offline:** the render process runs the same graph with no device, pulling blocks in order as fast as it can, with the readers filling the rings on demand. The result is the same mix as playback; a test runs one timeline with two device periods and with the render's frame requests, and compares the samples.
- **Audio plugins** (later): CLAP, LV2 and the app's own instruments and effects run in the audio engine's process as graph nodes. VST3 plugins share one VST3 host by default, apart from the audio engine; in the settings, the user may choose VST3 plugins that run alone, each in a VST3 host of its own. A VST3 plugin's node writes the block's input and events to shared memory, signals the VST3 host and waits for its answer within the period, and plays silence and marks the VST3 plugin stalled when the answer is late. A crash silences the nodes of that VST3 host, tells the user, and reloads its VST3 plugins from the state kept in their audio plugin slots.

## Rendering

Rendering the project into a media file is a command, `render.start`, whose job runs the render process; the interface's menu item is **Render…**. Renders queue on the `render` lane, one at a time.

1. **Checks:** the handler checks the params as text: an absolute output path, a known render preset and an optional range. The job's first check, on a worker, resolves the paths, refuses when media is missing, naming the files, and asks for agreement when the output file exists, with the file's identity as the fingerprint.
2. **The snapshot:** the app takes the snapshot that is current when the job starts, after any agreement, records its revision in the job file and in the job's result, and writes it into the job's folder, `<cache>/renders/<job id>/`, with its media paths as the project keeps them, and a job file naming the project's folder as the base for those paths, the render preset, the range and the temporary output `<name>.<random>.part` beside the output file.
3. **The process:** the app starts `mikser-studio --render <job folder>` with the instance's environment. Before MLT or FFmpeg is loaded, the render process moves its standard output to a private handle for the protocol and points its standard output and standard error (on Windows, their system handles too) at the null device; MLT's and FFmpeg's log callbacks become `log` lines. It loads the snapshot read-only, builds the same video graph and the same audio graph, runs the audio engine offline and encodes with MLT's `avformat` consumer, unpaced, with `real_time` at −1 (one worker thread, no dropped frames). The mix reaches the encoder through an MLT service of the media engine's own, which keeps a FIFO, pulls whole blocks from the audio engine in order, and gives each MLT frame exactly the samples it asks for (`mlt_audio_calculate_frame_samples`).
4. **Reports:** JSON lines on the protocol handle: `{"type": "progress", "done": 1200, "total": 4500}`, `{"type": "problem", "message": …}`, `{"type": "log", …}` (the app writes them to its log), and finally `{"type": "finished"}` or `{"type": "failed", "message": …}`. The app sends `{"type": "cancel"}` on its standard input; closed input also cancels. A test loads an MLT module that prints and checks that the stream still parses.
5. **The end:** on `finished`, while the job is still running, the app replaces the output file with the `.part` file in one step and publishes `job.finished`. On `failed`, a crash or an end without `finished`, the job fails with what the process reported, and the app deletes the `.part` file and the job's folder. A cancel arriving late still discards the file.

Render presets are data files in `src/render/presets/` (`h264-aac.json`), listed by `render.presets`.

## Plugins and connectors

Plugins come after the first version, as [CLAUDE.md](../CLAUDE.md) orders. Their room in the core is that everything they need is already a command, an event or a job.

- **The plugin host** (`src/plugins/`) runs each Lua plugin in a Lua 5.4 state of its own, on a thread of its own, through Lua's plain C API, in the sandbox of [stack.md's plugin host row](stack.md#plugins). The design adds: `require` loads only from the plugin's folder; a run limit is enforced by a count hook, and memory by the state's allocator; stopping can't be caught, since the sandbox's `pcall` and `xpcall` pass the plugin host's stop through, and once a plugin stops, every resume fails. Stopping never blocks the main thread; a plugin that does not stop is reported, marked failed, and its late answers dropped by a generation number.
- **Calls:** a plugin calls commands, waits on jobs and receives events. A call from Lua yields its coroutine (`lua_yieldk`) until the answer comes back through the queue, so plugin code reads as plain sequential code. Each call is a new call through the queue, with the plugin added to its origins; it names the revision the plugin saw, runs with the intersection of the plugin's manifest's permissions and its caller's, and never carries the user's agreement. A command a plugin serves runs in a coroutine of its own (see [The queue and the call context](#the-queue-and-the-call-context)). Values cross as copies, with limits on depth and size. The API that plugins call is described with LuaLS annotations generated from the command specs.
- **Manifests:** id, name, version, description, the API version, the entry file, permissions, network entries (`host:port`, narrow, never widened by settings, never the app's own API port), and a settings schema. A plugin saves its own settings without extra permissions. The manifest's file name is chosen when plugin work starts. Panels from plugins come later as data the app draws, never as QML.
- **Folders:** built-in plugins in the repository's `plugins/`, installed beside the program, with ids such as `mikserstudio.openai`; third-party plugins in `<data folder>/plugins/`, disabled until the user enables them; `MIKSERSTUDIO_PLUGIN_PATH` adds folders for development; `--no-plugins` loads none. Each plugin's specs, its tests, are in its `spec/` folder, run by a spec runner inside the app's own plugin host.
- **Network job kinds** (`src/connectors/`) are C++ and generic: `http.request` (with a size cap and no redirects), `http.stream_sse` (which delivers each part of a streamed answer as a job event) and `http.download` (which writes an answer to a file in the cache, with a size cap). Every request is checked against the plugin's network entries before it is sent.
- **Connectors** are Lua plugins built on those job kinds, one per shared, open API: the OpenAI-compatible API first, then ComfyUI with the user's own workflow files. The ComfyUI connector cancels only the prompts it queued, never stops or unloads anyone else's work, and fetches its outputs with `http.download`. What a connector asks ComfyUI to save goes in a subfolder named after the instance (`Mikser Studio`, `Mikser Studio Dev`, `Mikser Studio E2E`).
- **Capabilities** are data: one JSON contract per capability (`chat`, `transcription`, `images`; params and result) checked against each command that declares it. A caller runs a capability (`capability.run`, an example) and the user's default provider for it answers, so no caller names a connector.
- **Keys** follow [stack.md's keys row](stack.md#working-with-agents). The design adds: Lua never holds a key. A request names its connection, and the job kind fetches the key and inserts it, so the job kind knows the exact value to remove from titles, errors, results and logs, and a key goes only to its connection's own address.
- **The in-app agent** (later): a chat panel where the user asks an AI model to edit the project is a built-in plugin on the `chat` capability. Its calls carry `plugin:<id>` as their caller, so it is an agent under every rule on this page about callers: it names revisions and steps, never carries the user's agreement, and its steps are labeled with their origins. Since the user starts its work from the panel, the first origin of its calls is `user`, so under the rule of [Undo and batches](#undo-and-batches) its steps join the user's groups (see [Open questions](#open-questions)). Its conversations live in its own data, not in the project.
- **The app's MCP client** (later) connects to MCP servers that the user names and offers their tools to agents as commands of a capability; how it reaches servers that run over stdio is an open question.

## The interface

The interface (`src/ui/`) is a client of commands, like an agent. It reads snapshots, events and the audio engine's published state, and changes nothing except through commands.

- **The window, its menus and dialogs** are Qt Widgets, as are the settings window and docking. Menus are made from the command specs and the interface's menu table, which is data; the keymap is a file holding only the user's changes to the default keys. Every item, key and button runs a command, including play, seek and arranging panels.
- **The timeline and the schema forms** are Qt Quick, in `QQuickWidget`s on one QML engine. QML is written as a QML module of registered types, so its tools check it before it runs; there are no context properties. QML draws and C++ decides: the timeline's geometry (zoom, snapping, drop preview) and its edits are C++, and a drag becomes one command when it ends. Only visible clips get a delegate. The schema form builds a form from a JSON Schema, for command params and plugin settings alike: it draws the fields it knows how to draw and leaves the rest of the checking to `core`, which checks every value against the whole schema before a command runs.
- **One theme:** one theme file, with light and dark, from which the Widgets palette and style sheet and a QML singleton are made. It follows the system's color scheme unless the user picks one. The keyboard focus outline stays visible.
- **The dock seam:** the interface knows panels through its own `DockHost` interface: panel ids, areas, open panels, floating panels, workspaces. One class in `src/ui/docking/` implements it on `QMainWindow` and `QDockWidget`, and the include check keeps those classes out of every other file. Tests use a fake host. Every panel can be moved, docked and undocked, the monitor and the timeline too; a panel from a plugin that is gone keeps its place as a placeholder.
- **Workspaces** are the app's own JSON files, with a format version: the panels, their areas, tab order, sizes and floating geometry. A workspace is restored by placing the docks, never from Qt's saved-state bytes. The commands `workspace.save`, `workspace.load` and `panel.open` arrange the window for the user and an agent alike.
- **Showing the window:** it is built hidden, its surface settled, and shown once, as [stack.md's interface row](stack.md#interface) says.
- **The monitor** is a widget inside the widget tree that paints the newest due frame from the media engine's frame queue, converted to RGB on the media engine's thread. A surface that converts in a shader comes only if a measurement shows tearing or dropped frames.
- **Agents in view:** the history panel shows the steps in groups by author, can take back the top group at once, and can bring back the group that redo would bring back next; the status bar shows an agent's running commands and the questions waiting for the user's agreement; the job list shows each job with **Cancel**.
- **Selection** is the interface's, not the project's: it is not saved and not undoable. Agents read it (`selection.get`, and `selection.changed` when it changes) and may set it (`selection.set`) to show the user something, but their commands name objects by id; a command takes "the selection" only from the user.
- **Accessibility:** every control, in Widgets and QML, has an accessible name and role; focus moves in a defined order; every command is reachable from the keyboard; both themes meet contrast checks; a test fails on a control without a name.

## Code map

Each module is a folder in `src/` with a CMake library named `MikserStudio::<Module>`, such as `MikserStudio::Core` and `MikserStudio::Render`. `src/app/` builds the program `mikser-studio` instead, and the VST3 host will build its own program, in a folder named when its work starts. All code is in `namespace mikserstudio`, and each module's in `mikserstudio::<module>`, such as `mikserstudio::project`.

| Path | What it holds | Comes with |
|---|---|---|
| `src/core/` | Commands, command specs and their checks, the queue, the call context, `ProjectCommitter`, events, jobs and the `job.*` commands, agreement, JSON Schema checking (with jsoncons), the instance, the data folder's paths (resolved once, from `QStandardPaths`), the settings file and the logger. Qt Core, and jsoncons for JSON Schema. | the first version |
| `src/platform/` | Code that differs by system, behind small interfaces: restricting a file to the user's account, starting a detached process, standard streams and the console on Windows, crash reports. | the first version |
| `src/project/` | The project model and snapshot, the revision map, rational time and timecode, range edits, the file (reading, checking, migrating, saving), the project lock, undo, the media status map, and the project, media, timeline and `edit.*` commands. Qt Core only. | the first version |
| `src/engine/` | The media engine: MLT's runtime, the media opener, the probe, the timeline builder, playback sets and the frame queue, the playback commands, the audio readers, thumbnails and waveforms, and the audio service the render process encodes from. | the first version |
| `src/audio/` | The audio engine: the device, blocks, the graph, the rings, the clock, the converter at the master, loudness, offline running; later the mixer, MIDI, instruments and audio plugins. | the first version |
| `src/render/` | The render commands and the render job in the app. | the first version |
| `src/render/process/` | The render process's side: reading the job, moving the standard streams, running the engines, reporting. | the first version |
| `src/render/presets/` | The render presets, as data. | the first version |
| `src/api/` | The local API: routes, the session token, the discovery file, the event stream, the call timeout. | the first version |
| `src/mcp/` | MCP mode: the MCP protocol over stdio, the tool list made from command specs, elicitation for agreements, starting the app. | the first version |
| `src/ui/` | The interface: the main window, menus, keymap, dialogs, panels, the theme, the selection and window commands. | the first version |
| `src/ui/qml/` | The QML module: the timeline and the schema forms. | the first version |
| `src/ui/docking/` | The dock seam's one implementation, on `QMainWindow` and `QDockWidget`. | the first version |
| `src/app/` | The program: `main.cpp`, one parser for the command-line options, the start of each kind of process, `app.quit`, and the composition root that builds the modules in order and wires their interfaces. | the first version |
| `src/plugins/` | The plugin host: Lua states, the sandbox, manifests, permissions, the spec runner. | the plugin host |
| `src/connectors/` | Network job kinds, the network access check, keys through QtKeychain, redaction. | connectors |
| `tests/<module>/` | One Catch2 test program per module, mirroring `src/`, with its fakes. A fake that other modules' tests use too comes from its module's test folder, such as the test clock from `tests/core/` and the fake media opener from `tests/engine/`. | each module |
| `tests/e2e/` | End-to-end tests: the app started headless as Mikser Studio E2E, each case in its own folders, driven through MCP mode and the local API, ended with `app.quit`. | the first version |
| `tests/tools/` | The tests of the repository's tools. | the repository's tools |
| `plugins/` | Built-in Lua plugins and connectors, one folder each, with their `spec/` folders. | the plugin host |
| `tools/` | The repository's Python tools: `draw_icon.py`, `check_includes.py`, `check_spelling.py`, `check_terms.py`, `licenses.py`, `msys2_packages.py` and the list it keeps, `msys2-packages.txt`, and `make_test_media.py`, which makes the test media from FFmpeg's test sources into the build folder, never into the repository; later `installer.iss`. | the repository's tools |
| `cmake/` | CMake modules (PascalCase): `MikserStudioCompilerOptions.cmake`, the warnings and sanitizers of the project's own targets, and `MikserStudioModule.cmake`, the helper that declares a module and its test program. | the first version |
| `docs/` | The developer docs: `stack.md`, this page, `terms.md`, `interface-texts.md`, `development.md`; `images/`. | the docs |
| `.github/` | The workflows: `checks.yml` (builds and tests on Windows and Ubuntu, every check) and `e2e.yml` (with the first end-to-end test), later the release workflows; the setup the workflows share in `actions/`; `dependabot.yml`; `ISSUE_TEMPLATE/` and `FUNDING.yml`. | the repository |
| The root | `CMakeLists.txt`, `CMakePresets.json`, `.clang-format`, `.clang-tidy`, `pyproject.toml`, and the repository's documents. | the repository |

How the folders are organized:

- **One module per responsibility, named in one lowercase word**, matching its commit scope. The headers at the top of a module's folder are its interface; files in its `detail/` folder are its own, and no other module includes them.
- **A module that grows past about a dozen files splits into folders by role**, with includes running one way between them, as `ui/docking/` and `ui/qml/` do. A file's name doesn't repeat its folder.
- **Each module registers its own commands:** a module that has commands provides one function, such as `mikserstudio::project::registerCommands(CommandRegistry&, …)`, which the composition root calls. Each command spec is a JSON file beside its handler, named `<command-name>.command.json` after the last part of the command's id, with hyphens: `split-clip.command.json` for `timeline.split_clip`. The command specs are built into the library as resources, so the tools, the docs and the tests read them as data.
- **Code for a separate process gets its own place:** the render process's side is in `src/render/process/`, and the VST3 host gets its own folder.
- **A shared contract between two modules** is a small interface in the module that uses it, implemented by the one that provides it, and wired in `src/app/`. The audio engine's reader interface, which the media engine implements, is one; `ProjectCommitter`, which `project` implements, is another.

Commit scopes match the modules: `core`, `platform`, `project`, `engine`, `audio`, `render`, `api`, `mcp`, `ui`, `app`, `plugins` and `connectors` are the folders of the same name in `src/`, with their tests; `plugins/` takes `plugins`, and the built-in connectors take `connectors`; `tools` is the repository's tools and their tests; `release` is packaging and the release's own files. The VST3 host gets its scope with its folder. A change to `tests/e2e/` takes the scope of the part it tests, or none when it spans parts. `cmake/` and the build files take `build`, the workflows `ci` and `docs/` `docs`, with no scope.

## Include directions

`tools/check_includes.py`, run by the `Checks` workflow, reads the tables in this section. It fails on an include the tables don't allow, on a folder in `src/` or `tests/` that they don't name, on a C++ file directly in `src/` or `tests/`, and on a cycle. Library headers are matched without regard to case, as Windows finds them. A row for a module that is not built yet is allowed: it says where the module will sit before its code comes. `May include` lists every module that a module includes directly; nothing is inherited.

| Module | Folder | May include | Why |
|---|---|---|---|
| `core` | `src/core/` | nothing | It runs on Qt Core and jsoncons, under every other module. |
| `platform` | `src/platform/` | `core` | System-specific code behind small interfaces. |
| `project` | `src/project/` | `core` | The model knows commands, not playback or windows. |
| `audio` | `src/audio/` | `core`, `project` | It builds its graph from snapshots and defines the reader the media engine implements. |
| `engine` | `src/engine/` | `core`, `project`, `audio` | It follows the audio clock and feeds the audio engine. |
| `render` | `src/render/` | `core`, `platform`, `project`, `audio`, `engine` | It runs both engines offline and moves the render process's standard streams. |
| `api` | `src/api/` | `core`, `platform` | It serves commands and events, whatever they are. |
| `mcp` | `src/mcp/` | `core`, `platform`, `api` | A layer over the local API: it reads the API's discovery file and wire format, never the project, and starts the app detached. |
| `ui` | `src/ui/` | `core`, `project`, `engine`, `audio` | It reads snapshots, the frame queue and the audio engine's meters; it changes things only through commands. |
| `plugins` | `src/plugins/` | `core` | Plugins reach the app only through commands, events and jobs. |
| `connectors` | `src/connectors/` | `core`, `platform` | Network job kinds and keys. |
| `app` | `src/app/` | `core`, `platform`, `project`, `audio`, `engine`, `render`, `api`, `mcp`, `ui`, `plugins`, `connectors` | The composition root. |

| Test folder | May include | Why |
|---|---|---|
| `tests/e2e/` | only its own files | It reaches the app only through MCP mode and the local API, as an agent does. |
| `tests/tools/` | nothing | Python, which the check does not read. |

A library's headers are included only where this table says. When a header matches several rows, the longest prefix wins, so `<QtWidgets/QDockWidget>` belongs to the docking row.

| Library | Headers | Included only by |
|---|---|---|
| MLT | `<mlt++/`, `<framework/` | `src/engine/` |
| PortAudio | `<portaudio.h>` | `src/audio/` |
| libebur128 | `<ebur128.h>` | `src/audio/` |
| libsamplerate | `<samplerate.h>` | `src/audio/` |
| Later audio libraries | `<rtmidi/`, `<sndfile.h>`, `<fluidsynth.h>`, `<lilv/`, `<clap/` | `src/audio/` |
| Lua | `<lua.h>`, `<lauxlib.h>`, `<lualib.h>` | `src/plugins/` |
| Qt Gui | `<QtGui/` | `src/ui/`, `src/engine/`, `src/app/` |
| Qt Widgets | `<QtWidgets/` | `src/ui/`, `src/app/` |
| Qt docking | `<QtWidgets/QDockWidget>`, `<QtWidgets/QMainWindow>` | `src/ui/docking/` |
| Qt Quick and QML | `<QtQuick/`, `<QtQml/`, `<QtQuickWidgets/` | `src/ui/` |
| Qt Network | `<QtNetwork/` | `src/api/`, `src/mcp/`, `src/connectors/`, `tests/e2e/` |
| Qt HttpServer | `<QtHttpServer/` | `src/api/` |
| QtKeychain | `<qt6keychain/` | `src/connectors/` |
| The system's own APIs | `<windows.h>`, `<unistd.h>`, `<sys/` | `src/platform/` |
| jsoncons | `<jsoncons/`, `<jsoncons_ext/` | `src/core/` |
| Catch2 | `<catch2/` | `tests/` |

1. **A project header is included in quotes, by its path from `src/`** (`"core/CommandQueue.h"`), so the first part names the module. A library header is included with `<>`.
2. **Qt headers are included with their module's folder** (`<QtWidgets/QDockWidget>`, never `<QDockWidget>`), so the check knows which Qt module each is.
3. **No module includes another's `detail/` files.**
4. **A header at the top of a module's folder never includes MLT, PortAudio, libebur128, libsamplerate, Lua, QtKeychain, jsoncons or the later audio libraries**, so they never leak through an interface.
5. **`tests/<module>/` may include its module, the modules its row lists, and the fakes in those modules' test folders.**

A new folder in `src/` or `tests/` gets its row here, in the change that adds it, or the check fails. The check reads directions between modules; inside a module, the one rule it checks is the docking row above.

## Files and data

Every folder comes from `QStandardPaths`, resolved once in `core` for the instance; nothing is built from `%LOCALAPPDATA%` or `~` by hand. Subfolders are lowercase.

| What | Where (installed instance) | Notes |
|---|---|---|
| Settings | `<data folder>/settings.json` | With a format version. |
| Keymap | `<data folder>/keymap.json` | Only the user's changes to the default keys. |
| Workspaces | `<data folder>/workspaces/<name>.json` | The name percent-encoded; with a format version. |
| The log | `logs/mikser-studio.log` in Qt's app local data location on Windows (`%LOCALAPPDATA%\Mikser Studio\logs\mikser-studio.log`) and in its state location on Linux (`~/.local/state/Mikser Studio/logs/mikser-studio.log`) | Rotated by size, a few files kept. The render process's entries reach it through the app. |
| Cache | Windows `%LOCALAPPDATA%\Mikser Studio\cache`; Linux `~/.cache/Mikser Studio` | Thumbnails, waveforms, later proxies; the render jobs' folders (`renders/<job id>/`). Clearing it loses nothing. |
| The discovery file | `<data folder>/api.json` | `{"apiVersion", "baseUrl", "port", "token", "pid", "instance", "project"}`. Restricted to the user's account before the token is written, written in one step, removed on quit if it is still this app's. |
| The single-instance lock | `<data folder>/mikser-studio.lock` | One app per instance. |
| Third-party plugins | `<data folder>/plugins/<id>/`; their settings in `<data folder>/plugin-settings/<id>.json` | Later, with the plugin host. |

The data folder is `%LOCALAPPDATA%\Mikser Studio` on Windows. On Linux the system splits it: the settings, the keymap, workspaces and plugin settings are in `~/.config/Mikser Studio`, the rest in `~/.local/share/Mikser Studio`. The project lock lives beside the project file, not in the data folder, so it holds across instances.

| Instance | App identifier | Folder name | Chosen by |
|---|---|---|---|
| Mikser Studio | `io.github.infinitinker.mikserstudio` | `Mikser Studio` | a release build |
| Mikser Studio Dev | `io.github.infinitinker.mikserstudio.dev` | `Mikser Studio Dev` | a build from source |
| Mikser Studio E2E | `io.github.infinitinker.mikserstudio.e2e` | `Mikser Studio E2E` | `MIKSERSTUDIO_INSTANCE=e2e` in a build from source |

`e2e` is the only value of `MIKSERSTUDIO_INSTANCE`; any other value, or any value in a release build, is refused at start. The API's port is chosen by the system when the app starts and written to the discovery file; `--port` fixes it. The end-to-end tests give each case its own folders under a temporary folder, so cases never share a discovery file or a lock. Tests write only to temporary folders or the E2E instance's folders.

A release build, the one that makes the installed app, is one configured with `MIKSERSTUDIO_INSTALLED_APP=ON`, which only the release's build sets; every other build, the `release` preset's too, is a build from source.

Never written: keys for AI services (the keychain or environment variables only), anything beside the program's own files, and media paths in any form other than the project's.

## Open questions

- **The Linux package format,** decided before the first release.
- **`--headless` from a terminal:** the window program gives the terminal's prompt back at once, and `app.quit` stops it; whether it should do more is settled with the headless app.
- **A window without a blink:** the one-day spike that stack.md names confirms it before the interface is built on the window.
- **The VST3 host:** its protocol (a round trip in each period, or one period of latency), the channels on each system, and its folder and commit scope. Settled when VST3 work starts.
- **Where OpenFX plugins run:** in the app's process through MLT's `openfx` module, or in a host process. Their room in the file is the same either way; settled when OpenFX work starts.
- **The transports of the app's MCP client:** how it reaches MCP servers that run over stdio, which needs a job kind that starts a process; settled with the app's MCP client.
- **Scrubbing audio** while the user drags the playhead, with the timeline's work.
- **The in-app agent's group:** its steps carry `user` as their first origin, so they join the user's groups; whether they get a group of their own is settled with the in-app agent.
- **Where AI outputs live** once imported, since the cache may be cleared: settled with the connectors.
- **Patching the playback set in place** instead of rebuilding it, if a measurement on long timelines asks for it.
