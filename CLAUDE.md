# CLAUDE.md: watchstander-homeassistant

The Home Assistant integration of Watchstander (custom integration, domain `watchstander`). Public repository: write
everything as if anyone may read it.

## Rules

1. **Nothing from any real network or household:** no addresses (use `192.0.2.x` and `example.org`), host names,
   people, tokens, entity names of a real installation, or references to other projects or machines. Tests and
   examples use Home Assistant's Demo integration or made-up entities.
2. **English everywhere** in the repository: code, comments, documentation, commit messages.
3. **Every text a user sees goes in `custom_components/watchstander/translations/en.json`**, never in the code, so
   that a language is one more file. Log messages stay in the code, in English.
4. **Read only, always:** the integration asks the hub and sends reports. It never acts on anything in the hub's
   answers besides `reportNow` (no actions, no offers), and never calls a service that changes Home Assistant.
   Changing this is a security decision of its own, not a feature.
5. **The protocol is the hub's** (the deckhand endpoints with a machine's token; the report's `homeAssistant` part).
   It is described in the hub's repository, `docs/home-assistant.md`; when it changes there, it changes here in the
   same piece of work.
6. **Never commit or push unless asked.** "Save" = commit and push. Work on `main`.
7. **Bump `version` in `manifest.json`** with every release; the hub shows it as the integration's version.
8. **The icon is Watchstander's logo** (the hub's `favicon.svg`), drawn as PNG in `custom_components/watchstander/brand/`:
   `icon.png` 256×256 and `icon@2x.png` 512×512, transparent corners. Home Assistant reads it from there since 2026.3;
   when the logo changes, draw both again.

## Testing

- `pytest` with `pytest-homeassistant-custom-component` (`requirements_test.txt`), run by GitHub Actions on every push,
  with Home Assistant's `hassfest` and the Marketplace checks.
- Tried on a throwaway Home Assistant (a container with only the Demo integration) before any real one.
