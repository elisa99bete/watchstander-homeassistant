# Watchstander for Home Assistant

Home Assistant already knows what it can update: its core, its operating system, its add-ons, the integrations from
its Marketplace and some devices' firmware each have an update entity. This integration reports them to a
**Watchstander** hub (a self-hosted service that keeps everything that can be updated in one list), as one more
machine. There, an item can take its running version from Home Assistant, or follow only what Home Assistant offers.

**Read only.** It asks the hub every minute and sends it reports. It never runs, installs or changes anything,
whatever the hub answers.

## Requirements

- A Watchstander hub, version **0.27.0 or later**, that Home Assistant can reach.
- Home Assistant 2026.12 or later (the version it is tried on).

## Install

**Through the Marketplace:** add this repository as a custom repository (category: Integration), install
**Watchstander**, and restart Home Assistant.

**By hand:** copy `custom_components/watchstander` into your Home Assistant's `config/custom_components/`, and restart.

## Set up

1. In Watchstander, **Settings → Machines**: add a machine for Home Assistant (e.g. `ha`) and copy the token it shows
   (it is shown once).
2. In Home Assistant, **Settings → Devices & services → Add integration → Watchstander**: the hub's address (the one
   you open Watchstander at, with `http://` and the port) and the token.

The integration checks the hub before it is kept: a wrong token, an address with no hub, or a hub older than 0.27.0 is
said so. If the hub later refuses the token (a new one was made, or the machine was removed), Home Assistant asks for
a new one.

## What it sends

To your hub only, nothing anywhere else:

- **Every minute**, as it asks whether to report: how busy the machine is (processor and memory, read from
  `/proc/stat` and `/proc/meminfo` the way the hub's own agents read them; none outside Linux).
- **A report** when it starts, every hour, when you press Report now in Watchstander, and when an update entity
  changes (at most one a minute): Home Assistant's version and installation type, and every update entity with its
  installed, offered and skipped versions, its release notes link and its name.

## Entities

One device, **Watchstander**, with two diagnostic entities:

| Entity | What it says |
|---|---|
| Hub connection | whether the hub answered the last ask |
| Last report | when the hub last took a report |

## Translations

Every text the integration shows is in `custom_components/watchstander/translations/`. To add a language, copy
`en.json` to the language's code (e.g. `pt.json`) and translate the values.

## License

MIT, see [LICENSE](LICENSE).
