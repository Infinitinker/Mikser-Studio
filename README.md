<p align="center">
  <img src="docs/images/icon.png" alt="Mikser Studio icon: a mixing console's fader bank, with coral, amber and sky fader caps, on a violet badge" width="128">
</p>

<h1 align="center">Mikser Studio</h1>

<p align="center">
  <b>A multimedia studio you share with AI agents.</b><br>
  Create and edit video, sound, images and more, with the AI services you choose, local or online.
</p>

<p align="center">
  <a href="https://github.com/Infinitinker/Mikser-Studio/releases/latest"><img src="https://img.shields.io/github/v/release/Infinitinker/Mikser-Studio" alt="Latest release"></a>
  <a href="https://github.com/Infinitinker/Mikser-Studio/actions/workflows/checks.yml"><img src="https://img.shields.io/github/actions/workflow/status/Infinitinker/Mikser-Studio/checks.yml?branch=main&label=checks" alt="Checks on main"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0--or--later-blue" alt="License: GPL-3.0-or-later"></a>
  <img src="https://img.shields.io/badge/platform-Windows-555" alt="Platform: Windows">
  <img src="https://img.shields.io/badge/works-offline-2ea44f" alt="Works offline">
</p>

## What it does

Mikser Studio starts over in this repository, and it has no code here yet: everything below is planned. It is to be a video editor with an AI pipeline that you share with AI agents:

- **Commands for you and for agents** (planned): the interface, a local API and AI agents, through MCP, all run the same commands, so an agent can do whatever you can do in the editor.
- **Connectors to the AI services you run** (planned): a connector lets Mikser Studio use an AI service, on your computer or online. Connectors speak shared, open APIs, such as the OpenAI-compatible one many AI services speak, so one connector serves every AI service that speaks its API.
- **Open standards** (planned): Mikser Studio reads and writes open formats and speaks open protocols, rather than rebuilding other programs' features one by one.

The first version is to import, cut and render video, and an agent will be able to do all of it through the API.

## Getting started

Mikser Studio has no release and no code yet. This section fills in as the first version takes shape: how to install Mikser Studio and how to make a first cut.

## Questions

**Where is the earlier code?**
Mikser Studio began as a proof of concept, which is kept privately; nothing of it is published here. This repository starts from scratch.

**When can I try it?**
With the first release, which is to import, cut and render video. To hear when it comes, watch this repository on GitHub for releases (**Watch → Custom → Releases**).

**Where will my settings be?**
On Windows, in `%LOCALAPPDATA%\Mikser Studio`, with your keymap, workspaces and the logs. On Linux, the settings, keymap and workspaces will be in `~/.config/Mikser Studio`, and the logs in `~/.local/state/Mikser Studio/logs`. Keys for AI services will never be written to a file: they will be kept in the system's keychain, which is Credential Manager on Windows, or taken from an environment variable.

## Contributing

Fixes and ideas are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md).

<!-- shared-start: the text up to shared-end is the same in every project; change it only where all projects change together. -->

Found a security problem? Please report it privately, as [SECURITY.md](SECURITY.md) describes.

Further documentation:

<!-- shared-end -->

- [CONTRIBUTING.md](CONTRIBUTING.md): connectors and code
- [SECURITY.md](SECURITY.md): reporting a security problem

## Support

Mikser Studio is free, with no ads and no tracking. If it helps you, you can buy me a coffee:

<!-- shared-start: the text up to shared-end is the same in every project; change it only where all projects change together. -->

<p>
  <a href="https://ko-fi.com/infinitinker"><img src="https://img.shields.io/badge/Ko--fi-support-FF5E5B?logo=kofi&logoColor=white" alt="Support on Ko-fi"></a>
  <a href="https://buycoffee.to/infinitinker"><img src="https://img.shields.io/badge/buycoffee.to-support-FFB400" alt="Support on buycoffee.to"></a>
</p>

Ko-fi takes cards and PayPal; buycoffee.to suits supporters in Poland, with BLIK and Polish bank transfers.

<!-- shared-end -->

## License

Copyright (c) 2026 Infinitinker. Mikser Studio is free software under the GNU General Public License, version 3 or any later version (GPL-3.0-or-later); see [LICENSE](LICENSE).

The licenses of the libraries Mikser Studio ships with will be listed in `THIRD-PARTY-NOTICES.md`, which comes with the first dependency that ships.

Mikser Studio is not affiliated with or endorsed by the makers of the software it works with.
