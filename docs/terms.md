<!-- shared-start: the text up to shared-end is the same in every project; change it only where all projects change together. -->

# Terms

Each concept has one name, used in the interface, the code, file names, storage keys, the docs and commit messages, and never the words in its `Not` column, though one of them may still be the name of another concept.

## Shared terms

| Term | Meaning | Not |
|---|---|---|
| user | The human who uses the app. The interface may address the user as “you”. | person, customer |
| app | The program itself. “Apps” still means programs in general where the system’s own words say so, as in Smart App Control. A project’s own table may give the word a meaning of its own. | |
| instance | One of the app’s three forms, each with its own name and folders: the installed app; Mikser Studio Dev, run from source; and Mikser Studio E2E, which the end-to-end tests run. | copy, mode, variant |
| the system | What the app runs on: Windows, macOS or Linux. “Platform” is only for the target of a release and for the code that differs by system: the platform module (code.platform) and the README’s platform badge. | OS, operating system |
| quit | Ending the app: **Quit** in the interface. “Close” is for a window. | exit |
| interface | The visible part of the app. In the code, `ui` may still name it. | UI, GUI |
| folder | A folder on the disk. “Directory” only where an API or a tool names it so. | directory |
| data folder | The folder where the app keeps the user’s settings and data, one name even where the system splits it into several folders. | app data, profile folder, config folder, per-user folders |
| settings | What the user chooses, and the Settings window or tab where they choose it. `config` may name a tool’s files, and `options` the command line’s. | preferences, options, configuration |
| cache | Files the app can fetch or make again: clearing it loses nothing. | |
| log, logs folder | The log is what the app writes down as it runs, for the user to read; the logs folder holds its files. | |
| enable, disable | Making a feature, a plugin or a part of the app work, or stopping it: **Enable** and **Disable** in the interface, “enabled” and “disabled” in the docs and the code. | turn on, turn off, activate, switch on |
| command | Something the user or an agent runs, the same way from a menu, a shortcut or the local API. | action, operation |
| shortcut | The keys that run a command. | hotkey, accelerator |
| render | Working out the result’s pixels or sound from the project: on screen while the user works, or into a media file, such as a video, an image or a sound, that the user keeps. | export (for a media file) |
| export, save, import | Export writes the project’s own data in another program’s format, such as OpenTimelineIO or OBJ; save keeps the user’s work in the app’s own file; import brings a file in. | render (for another program’s format) |
| plugin | A part found through a manifest or an entry point, so adding one changes neither the core nor the interface. | extension, add-on |
| built-in plugin | A plugin that ships with the app. | bundled plugin, core plugin |
| third-party plugin | A plugin that does not ship with the app, such as one the user writes or adds. | own plugin, user plugin, external plugin |
| module | A part of the code: a package, or a folder with its build target. Never a plugin. | |
| source, stage, sink | The nodes of a pipeline: a source makes data, a stage changes it on the way, a sink takes the result. | producer, filter, output |
| local API | The app’s versioned HTTP API on 127.0.0.1, with its stream of events. “API server” is only the part that serves it. | server, remote control |
| agent | An AI program that drives the app through its local API. | bot, assistant |
| end-to-end tests | Tests that drive the built app as the user does: `e2e` in identifiers, `E2E` in names. | |
| release, release file, Windows zip | The published version, each file of it, and the zip of the Windows release. | portable |
| checksum | The SHA-256 the user checks a downloaded release file with. | hash |

## This project’s terms

The concepts of this project alone. A shared term means something else here only where this table says so.

<!-- shared-end -->

| Term | Meaning | Not |
|---|---|---|
| owner | The person who decides about Mikser Studio: its stack, its design and changes to its CLAUDE.md. “Owner” never names a process, a thread or a caller. | maintainer, lead |
| app | Here the running program that holds a project, with a window or headless: one per instance. MCP mode, the render process and the VST3 host are processes of their own, never “the app”. | server, daemon, backend |
| program | `mikser-studio`, the one program that runs as the app, as MCP mode and as the render process. The VST3 host will be a program of its own. | binary, executable |
| headless app | The app started with `--headless`: no window and no interface, with the same commands, engines and local API. | server mode, background mode |
| MCP mode | The program started with `--mcp` by an agent’s MCP client: it speaks MCP over stdio as a client of the local API, holds no project, and starts the app when none runs. | MCP server (for MCP mode), MCP bridge, MCP plugin |
| render process | The program started by the app as `mikser-studio --render <job folder>`, one per render: it renders a saved snapshot of the project into a media file with the same engines, and reports in JSON lines. It holds no project lock and serves no API. | export process, encoder process, headless app (the headless app holds a project) |
| VST3 host | A process of its own (later) that runs VST3 plugins apart from the app, so a crash in one can’t take the app down: one that the VST3 plugins share, and one more for each VST3 plugin the user runs alone. | plugin bridge, plugin server |
| the core | The two modules on Qt Core alone: `core` (commands, events, jobs and agreement) and `project` (the project model, its file and undo). In code font, `core` is the first module alone. | kernel, backend |
| composition root | The code in `src/app/` that builds the modules in order and wires their interfaces: the one place that knows every module. | bootstrap, app factory |
| main thread | The thread that runs the interface, the command queue, the current snapshot, undo and events. It never waits. | UI thread, GUI thread |
| worker | A thread of the app’s thread pool, which runs most jobs’ work: files, probing, analysis, and reading and writing the project file. | background thread, helper thread |
| single-instance lock | `mikser-studio.lock` in the data folder, which lets one app run per instance: a second start hands its files to the running app and ends. Not the project lock. | app lock, instance mutex |
| first version | The first app that works end to end: it imports, cuts and renders video with its sound, through the interface and the local API, with an end-to-end test that drives it all. | MVP, alpha |
| room | A later part’s place in the project file and in the core’s interfaces, made before its code, so the part fills it and never moves what is there. | stub, reserved field |
| project | What the user works on: its media items and timelines, saved as one `.msproj` file. The app holds one project at a time. | document, session, workspace (a workspace arranges the window) |
| project file | The `.msproj` file: JSON with a format version, close to OpenTimelineIO’s model. Saving replaces it in one step. | project document, save file, scene |
| project folder | The folder the project file is in. Media paths are stored relative to it. | project directory, root folder |
| format version | `version` in the project file, a workspace file or the settings file: it rises with every change to the file’s shape. | schema version, revision (a revision counts the project’s changes) |
| project lock | The lock file the app holds beside an open project (`Interview.msproj.lock`), so no second app of any instance opens it. Not the single-instance lock. | lease, file lock |
| snapshot | The project at one revision, immutable: a command makes a new one, and every other thread reads whole snapshots. Snapshots share every object a change did not touch. | project view, model copy, document |
| media item | The project’s object for one media file: its name, kind, reference, range and probed streams, shown in the media panel. A clip plays part of one. | asset, clip (a clip uses a media item) |
| media file | A video, sound or image file on the disk: one that a media item refers to, or one that a render writes. | asset, medium |
| proxy | A smaller copy of a media file for playback (later): a cache entry keyed by media id and file identity, never in the project file. Playing proxies is a playback setting; rendering uses the original files. | optimized media, preview file |
| file identity | A file’s size and modification time, which the project keeps for each media item so that a changed file is noticed. | hash, checksum (a checksum is a release file’s) |
| stream | One video or audio stream of a media file, as probed: its index and kind, and its rate, size, rotation and color tags, or its channels and sample rate. A clip plays one stream. | track (a track is the timeline’s) |
| media status map | What the app found out about each media item’s file (present, missing, changed), kept beside the snapshot, never in the project file or the history. | media state, file status |
| timeline | Tracks in order with their markers, at the timeline’s own rate, sample rate and frame size. The first version has one, the main timeline, and commands act on it. | sequence (a sequence is an image sequence’s or the events’) |
| track | A row of the timeline holding clips of one kind, video or audio (later MIDI and subtitles), with `enabled` and a display name such as V1 that carries no meaning. The first track is at the bottom. | layer, lane (a lane runs jobs) |
| clip | Part of a source placed on a track, at its place (`at`), with `enabled`, its effects and its markers. | segment, region |
| source | Here a clip’s source, in place of the shared meaning: what it plays, a media item with the stream and the range it uses (later a nested timeline, a generator, text or notes). In the engines, a pipeline’s nodes are MLT services and the audio graph’s nodes, never sources, stages or sinks. | media reference, origin (an origin is a caller) |
| time | A whole number at an integer rational rate, `{"value": 1001, "rate": [30000, 1001]}`, exact across rates. “Rational time” is the same term, where it is set against musical time. | timestamp, float seconds, media time |
| range | A start and a duration, both times. A clip’s source range is the part of its source it plays. | span, interval, in and out points |
| timeline time | Time from the timeline’s start, at its rate: clips’ places, the markers of tracks and of the timeline, and automation are in it. | global time, sequence time |
| source time | Time in a clip’s source, at the rate of the stream it plays: a clip’s markers and keyframes are in it, so they stay with the picture through trims. | clip time, local time |
| timecode | A time written as hours, minutes, seconds and frames at a rate, as the interface shows it. A media file’s embedded timecode is the start of its media item’s range. | TC, SMPTE time |
| gap | What lies between two clips on a track: never stored, and written as OpenTimelineIO `Gap` items only on export. | empty clip, filler, blank (MLT’s own object) |
| link group | Clips of one media item, at most one per track, that the timeline commands keep in step, such as a video clip and its sound. | linked clips, clip group, group (a group is the history’s) |
| marker | A named, colored range with a comment, on the timeline, a track or a clip. A clip’s markers are in its source time. | cue, bookmark, locator, flag |
| effect | An MLT service, an OpenFX plugin or an audio plugin that changes a clip’s or a track’s picture or sound, in order in `effects` (later). On an audio track they are its mixer channel’s inserts. | filter (MLT’s word), FX, shader |
| transition | A change on a track from one clip to the next, or from or to a gap (later): video kinds are MLT services, and on audio tracks the audio engine runs the crossfade. | blend, segue |
| keyframe | A param’s value at a time on an effect, with its interpolation (later). A param is in `params` or in `keyframes`, never both. | animation point, key (a key is the keyboard’s, a JSON object’s or an AI service’s) |
| automation | Points on a track that change a param over timeline time, or over ticks on a beat track (later). An automated param is never keyframed. | envelope, automation lane |
| tempo map, musical time | The tempo map is the timeline’s tempo points with their meter (later). Musical time counts ticks, 960 per quarter note from the timeline’s start, and is written as `{"ticks": …}`. | bar time, PPQ time |
| beat track | A track with `timebase: "beats"`, whose clips are placed in musical time (later). | beat-locked track |
| command spec | The data that describes a command: its id, title, description, params and result schemas, `changes`, `job`, `agreement`, permission, capability and hints. Each is a `<command-name>.command.json` file beside its handler, and each MCP tool is made from one. | command descriptor, command manifest |
| handler | The C++ code that runs a command, registered by its module, or the plugin host for a command a plugin serves: it reads the snapshot and the params and returns a result and, for a command whose `changes` is `project`, a proposed change, never blocking. | executor |
| command queue | The one queue on the main thread that every call runs through, one at a time, in the order the calls arrive. | dispatcher, command bus |
| call | One run of a command: its id, its params and its call context, submitted to the command queue, which answers it later. | invocation, execution, request (an HTTP request carries a call) |
| edit | A call that changes the project’s content, such as a move, a trim, a split or a removal: each lands as its own step. Undo, redo and a batch are not edits; a batch holds edits. | mutation, operation, action |
| change | What one call commits to the project: a new snapshot, one revision and one `project.changed` event, whether it makes one step, a batch’s steps, or takes back or brings back steps. | transaction, patch, commit (as a noun, a commit is git’s) |
| revision | The number that grows by one with every change the queue commits to the project. A caller names the revision it saw, and the app refuses its call when what it touches is newer. | version (a file has a format version, a plugin a version), generation (a generation number drops late data) |
| revision map | For every id that has been in the project, the revision that last added, changed or removed it. It lives in memory, never in the file. | change log, history (the history is undo’s) |
| history | The project’s one linear list of at most 1,000 steps: every new step lands on top of it, whoever made it, and undo and redo move along it. “Undo history” is the same term, where the history alone could be read otherwise. | undo stack, journal, change log |
| step | One entry of the history: an id, a label such as “Split clip”, the origins, the batch’s id when a batch made it, and the snapshots before and after. “Undo step” is the same term, where a step alone could be read otherwise; a job’s work has no steps. | undo entry, undo command |
| group | Consecutive steps by the same author. The history panel shows the groups, and undo and redo can take back or bring back a whole group at once. | transaction, chunk, macro |
| author | The first origin of a call (`user`, `mcp:<client>`, `api:<client>` or `plugin:<id>`), which a step’s group belongs to. | maker, creator, owner (the owner decides about the project) |
| batch | One `edit.batch` call: a list of edits run all or nothing, which lands as one step per edit, in its author’s group, the steps sharing the batch’s id. | transaction, macro, group (a group is by author) |
| clean point | The step that was on top of the history when the project was saved: undoing or redoing back to it leaves the project clean. | save point, saved state |
| range edit | A split, a removal of a range, closing gaps or a ripple: a pure function from a track’s clips to the clips it leaves, applied as one new snapshot. With `ripple`, the later clips move to close what was removed. | shuffle edit, close-up |
| call context | What a call carries besides its params: its origins, its permissions, the revision its caller saw, and any agreement the user gave for exactly this call. | caller info, request context |
| origin | One typed caller in a call’s chain: `user` (the interface), `api:<client>`, `mcp:<client>`, `plugin:<id>` or `app` (the app’s own work). It labels steps, events and jobs and is never a credential. | principal, source (a source is a clip’s) |
| caller | The last origin of a call’s chain: the one that the rules about naming a revision, naming a step and agreement are about. | requester, invoker |
| client | A program that talks to the local API or to MCP mode, such as an agent’s MCP client, a script or a test. It names itself in the `Mikser-Studio-Client` header, or when it connects to MCP mode. | consumer, peer |
| MCP client | The program an agent runs in, such as Claude Code, which starts MCP mode from its settings and speaks MCP with it. | agent’s client, MCP host, agent app |
| app’s MCP client | The app’s own part (later) that connects to the MCP servers the user names and offers their tools as commands of a capability. The owner names it when its work starts; until then it is “the app’s MCP client”, never a plain “MCP client”. | MCP client (alone: an MCP client is the agent’s) |
| permission | What a caller needs for a command: `project.read`, `project.write`, `files`, `network` or `interface`. A call has only the permissions that every caller along its chain has. | grant, scope (a scope is a commit’s) |
| agreement | The user’s yes to one destructive call, given in the window or through MCP elicitation, or to all those from callers other than the user by starting the app with `--unattended`. The app enforces it for every caller that is not the user; the user’s own destructive call asks in the window as editors do, with buttons that name what they do. | confirmation, consent, approval (approval is the owner’s) |
| destructive call | A call that would destroy work that undo can’t bring back: closing with unsaved changes, overwriting a file or deleting one. Dropping the steps that redo would bring back is not destructive. | dangerous call, irreversible action, destructive command |
| pending agreement | What the app records when a caller other than the user makes a destructive call: an id, the command, a digest of its params, a fingerprint of what would be lost, the caller, the question and an expiry of five minutes. | agreement request, ticket |
| unattended run | The app started with `--unattended`, when no one is there to ask: destructive calls from other callers run as agreed, and the log records each one. | auto-approve mode, yes-to-all |
| elicitation | MCP’s form that MCP mode asks the agent’s MCP client to show the user, with an agreement’s question and one yes-or-no field. | popup, prompt |
| event | What the app publishes for every change, with `seq`, `run`, `type`, origins and a payload. A client reads the events after the last `seq` it saw, as server-sent events. | notification, signal (a signal is Qt’s) |
| state event | An event marked `state`, such as `job.progress` or `playback.changed`, which may be merged with a newer one when a listener is behind. | transient event, coalesced event |
| listener | A part of the app, off the main thread, that reads events through a bounded inbox of its own, which merges the state events it has not read yet. A client reads events through the local API instead. | subscriber, observer |
| session token | The 32 random bytes in the discovery file that every request to the local API carries as `Authorization: Bearer`, except a health request that asks only whether the app is up. It is never logged. | API key, password, key (a key is an AI service’s secret) |
| discovery file | `api.json` in the data folder: the local API’s address, port and session token, and the app’s process id, instance and project, so a client finds the running app. | port file, config file |
| job | Work that takes time, such as probing, analysis or a render, which runs off the main thread: on a worker, in the render process, on a plugin’s thread or on the network thread. It has an id, a kind, a title, a lane, its starter’s origins, a parent, a state and progress. | background operation, task (a task is MCP’s) |
| job command | A command whose spec has `job: true`: its call answers with its job. A command that a plugin serves is always one; `job.list`, `job.get` and `job.cancel` are not. | long command, async command |
| lane | A line of jobs that runs one at a time, beside the other lanes: `probe`, `analysis`, `render`, `gpu`, and a plugin’s own lanes. | channel (a mixer channel is the mixer’s), pool (a pool holds the workers) |
| starter | The call that started a job. Its origins label the job, and the job’s result is applied with them. | initiator, owner (the owner decides about the project) |
| media engine | `src/engine/`, the only module that uses MLT: it opens and probes media, builds the video graph and the playback sets, decodes the picture into the frame queue and provides the audio readers. | video engine, MLT engine, renderer |
| media opener | The one code path that checks a path (resolved, local, no URL, no MLT service string) and opens the file with an MLT service named for its kind, for the probe, the timeline, analysis and rendering. | importer, file loader |
| probe | The job on the `probe` lane that reads a media file’s streams, range, timecode, rates, size, rotation and color tags into its media item. | scan, analysis (analysis makes thumbnails, waveforms and loudness) |
| video graph | The MLT objects that the timeline builder makes from a snapshot for the picture: a playlist per video track, composited in a tractor. Sound is never in it. | render graph, pipeline, MLT graph |
| timeline builder | `TimelineBuilder::build`, a pure function from a snapshot and an opener to the video graph and the problems it met. | graph factory |
| playback set | What the media engine builds from one snapshot to play it: the video graph, an audio reader and a ring for each audio track, and the audio graph. The audio engine switches to a new one as a whole. | playback graph, pipeline |
| frame queue | The decoded frames the media engine keeps ahead of the play position, keyed by timeline time and generation number, from which the monitor paints. | frame buffer, frame cache |
| generation number | A counter raised when what it guards starts over, so late data that carries an older one is dropped exactly. Playback’s is raised by a seek, a speed change or a new playback set, and frames and audio blocks carry it; the plugin host keeps one for each plugin’s answers (later). | epoch, revision (a revision counts the project’s changes) |
| transport | Playback’s state, playing, paused or `prerolling`, which the playback commands change: `playback.play`, `playback.pause` and `playback.seek`. | player, deck, transport commands (they are the playback commands) |
| play position | Where playback is: the count of timeline samples that the clock has advanced, with the time it reaches the device. The audible position, what is heard now, is worked out from it. | current time, cursor, sample position |
| audio engine | `src/audio/`, the app’s own engine that plays all sound on the audio thread through PortAudio: it runs the audio graph over the tracks’ rings, keeps the clock and measures loudness. | sound engine, audio backend |
| audio thread | The audio engine’s thread with real-time priority, on which the PortAudio callback runs the audio graph block by block. It takes no lock, allocates nothing and never waits. | real-time thread, audio real-time thread, callback thread |
| device | What the audio engine plays to through PortAudio, such as a sound card, opened at the timeline’s sample rate when it can. It is the audio graph’s last node. | output device, sound device |
| period | The number of samples the device asks for in each callback. The callback runs as many blocks as a period needs. | buffer size, callback size |
| audio graph | The nodes the audio engine runs for one playback set, built off the audio thread from a snapshot: a node per audio track, the master and the device; later buses, effects, instruments and audio plugins. | signal chain, audio pipeline |
| block | The fixed 64 samples the audio graph always runs in, in playback and in rendering alike. | chunk, frame (a frame is the picture’s) |
| audio reader | One per audio track in each playback set: MLT objects of the media engine’s own that read the track’s samples ahead of the play position into its ring. The audio engine defines its interface. | decoder thread, audio producer, audio source |
| ring | A buffer of fixed size: the audio engine’s lock-free rings carry each audio track’s samples, the playback commands and old playback sets between threads, and the app keeps its recent events in a bounded ring. | circular buffer, ring buffer |
| preroll | Filling a new playback set’s rings from the play position plus 200 ms before the audio thread switches to it. The old set plays meanwhile; after a seek, the transport reads `prerolling` until the rings are full. | warm-up, buffering |
| underrun | A ring that ran dry: the audio engine plays silence and counts it. | dropout, glitch, xrun |
| clock | What advances the play position: the audio engine counting timeline samples as the device plays them, the master clock that the picture follows. With no device, or headless, a silent clock advances it from a steady clock. | timer, sync source |
| loudness | Measured in LUFS with libebur128, off the audio thread, from a copy of the master’s blocks, and published with the meters. | volume |
| audio plugin | A CLAP, LV2 or VST3 plugin, or one of the app’s own instruments and effects, run in the audio graph (VST3 plugins in a VST3 host). Never a plain “plugin”, which is a Lua plugin here. | VST (for all formats), audio extension |
| audio plugin slot | The place in the project file that holds one audio plugin: its format, its id, its version, and its params or its saved state. | plugin instance, rack |
| instrument | An audio plugin, or one of the app’s own, that makes sound from MIDI notes, in a MIDI track’s `instrument` slot (later). | synth, generator (a generator is a clip’s source) |
| mixer | The audio and MIDI tracks’ mixer channels, the buses and the master (later). | mixing desk, mixer board |
| mixer channel | A track’s place in the mixer: gain, pan, mute, solo, its output and its sends, with the track’s effects as its inserts. | strip, mixer track |
| bus | A mixer channel with an id, a name and its own effects, which tracks’ outputs and sends feed (later). | group track, aux, submix |
| send | A part of a mixer channel’s sound sent on to a bus, at an amount in dB, before or after the fader (later). | aux send, tap |
| master | The mixer’s last channel, which every output ends in, with its effects and a loudness target. The audio engine converts the rate only at its output. | main bus, main out |
| render job | The job of `render.start`, on the `render` lane: it checks the media and the output file, takes a snapshot, runs the render process and replaces the output file when it finishes. | export job, encoding job |
| job folder | `<cache>/renders/<job id>/`: the snapshot a render reads, and its job file. | work folder, render folder |
| job file | The file in a job folder that names the project’s folder, as the base for the snapshot’s media paths, the render preset, the range and the temporary output. | job manifest, render settings |
| render preset | A data file that sets a render’s format, codecs and output color space, such as `h264-aac`, listed by `render.presets`. | export preset, encoding preset |
| output file | The media file a render writes, named by `render.start`’s `path`. The render writes `<name>.<random>.part` beside it and replaces it in one step. | export file, destination, target (a target is the master’s loudness, an automation’s or CMake’s) |
| plugin | Here a Lua plugin, in place of the shared meaning: a part with a manifest, which the plugin host runs and which reaches the app only through commands, events and jobs. A CLAP, LV2 or VST3 plugin is an audio plugin, never a plain “plugin”. | Lua script, Lua extension |
| plugin API | What Lua plugins call: commands, events and jobs, described with LuaLS annotations generated from the command specs. A manifest names the plugin API version it was written for. A plain “the API” is the local API. | Lua API, scripting API |
| plugin host | `src/plugins/`, which runs each Lua plugin in a Lua state of its own, on a thread of its own, in a sandbox, with a run limit and a memory limit. | Lua host, runtime, interpreter, VM |
| manifest | A plugin’s file that names its id, name, version, description, API version, entry file, permissions, network entries and settings schema. Its file name is chosen when plugin work starts. | descriptor, package file |
| network entry | A `host:port` that a plugin’s manifest lets it reach, never widened by settings, and never the app’s own API port. | whitelist, firewall rule |
| spec | A plugin’s test, in its `spec/` folder, run by the spec runner inside the app’s own plugin host. A command spec is a command’s data, never a plain “spec”. | test script |
| AI service | A program that runs AI models, on the user’s computer or online, such as ComfyUI or a service with the OpenAI-compatible API, which a connector reaches. Mikser Studio runs and ships no models itself. | AI tool, AI backend, AI provider (a provider is a command) |
| connector | A Lua plugin built on the network job kinds, one per shared, open API, such as the OpenAI-compatible API or ComfyUI. | integration, adapter, bridge |
| capability | A kind of work, such as `chat`, `transcription` or `images`, with one JSON contract for its params and result, which commands declare. A caller asks for a capability, never for a connector. | service type, ability |
| provider | A command that provides a capability. The user’s default provider for a capability answers when a caller runs it. | vendor |
| network job kind | A C++ job kind for the network, in `src/connectors/`: `http.request`, `http.stream_sse` and `http.download`, each request checked against the plugin’s network entries. | HTTP client, network service |
| connection | A connector’s entry for one AI service: its address, with the key stored for it. A request names its connection, and the key goes only to that address. A network link to the local API is an HTTP connection. | endpoint, account (an account is the system’s) |
| key | The secret an AI service asks for, kept in the system’s keychain through QtKeychain or set by an environment variable, never in a file. Lua never holds one. A plain “key” keeps its everyday senses too, a key on the keyboard and a key of a JSON object, such as a project file’s, so the secret is named with its AI service or its connection where the sense is not clear. | API token, password |
| in-app agent | A built-in plugin on the `chat` capability (later): a chat panel where the user asks an AI model to edit the project. It is an agent under every rule about callers, though it calls commands from inside the app, not through the local API. | assistant, copilot, AI panel |
| window | The app’s main window, in Qt Widgets: its menus, dialogs, panels and status bar. A headless app has none. | main frame |
| panel | A part of the window that can be moved, docked, undocked and floated, such as the timeline, the monitor, the media panel or the history panel. `panel.open` opens one. | pane, tool window |
| dock, dock seam | A dock is the `QDockWidget` that holds a panel; the dock seam is the interface’s own `DockHost` interface for panels, areas and workspaces, with its one implementation in `src/ui/docking/`. | dock manager, docking layer |
| workspace | A saved arrangement of the panels: their areas, tab order, sizes and floating geometry, in a JSON file of the app’s own with a format version. | layout, perspective |
| theme | One theme file, with light and dark, from which the Widgets palette and style sheet and a QML singleton are made. It follows the system’s color scheme unless the user picks one. | skin, look, token file (a token is the session token) |
| monitor | The panel that shows the picture: it paints the newest due frame from the frame queue, inside the window. | viewer, player, program monitor, preview |
| playhead | The line on the timeline at the play position, which the user drags to seek. | scrubber, time indicator |
| history panel | The panel that shows the history’s steps in groups by author. It can take back the top group, or bring back the next one, at once. | undo list, undo view |
| media panel | The panel that lists the project’s media items. | media bin, bin, pool |
| job list | The jobs the main thread keeps, and the list in the window that shows them, each with **Cancel**. | task list, activity panel |
| status bar | The bar along the window’s bottom: an agent’s running commands, the questions waiting for the user’s agreement, and short messages. | footer, info bar |
| selection | What the user selected in the interface: not saved and not undoable. Agents read it and may set it to show the user something, but their commands name objects by id. | active clip, focus (focus is the keyboard’s) |
| keymap | `keymap.json` in the data folder: only the user’s changes to the commands’ default keys. | shortcut map, key config |
| menu table | The interface’s data that places commands in its menus. A command spec never holds menu placement. | menu config, menu manifest |
| schema form | A form the interface builds from a JSON Schema, for a command’s params and a plugin’s settings alike: it draws the fields it knows, and `core` checks every value. | generated form, dynamic form, property editor |

## Words the terms check refuses

These words have no other honest sense in this project, so `tools/check_terms.py` refuses them, in any case and with a plural *s*, in every tracked Markdown file and everywhere in `src/`, which holds the interface’s texts. It skips the cells under a **Not** column, such as this table’s. A line that needs one of them names it and says why in a comment on that line: `terms-check: allow <word> (<reason>)`. Every other question of terms is for review.

| Not | Use |
|---|---|
| hotkey | shortcut |
| add-on, addon | plugin |
| preferences | settings |
| MVP | first version |
| xrun | underrun |
