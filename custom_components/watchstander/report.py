"""The report: Home Assistant's version and every update entity, as the hub reads them."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.const import ATTR_FRIENDLY_NAME
from homeassistant.core import HomeAssistant, State

from .const import UPDATE_DOMAIN

# What the hub needs of an update entity; a change to any of them is worth a report.
WATCHED_ATTRIBUTES = ("installed_version", "latest_version", "skipped_version", "release_url")


def _text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def update_entry(state: State) -> dict[str, Any]:
    """One update entity, with its attributes as Home Assistant keeps them (null when it does not know one)."""
    attributes = state.attributes
    return {
        "entityId": state.entity_id,
        "title": _text(attributes.get(ATTR_FRIENDLY_NAME)),
        "installedVersion": _text(attributes.get("installed_version")),
        "latestVersion": _text(attributes.get("latest_version")),
        "skippedVersion": _text(attributes.get("skipped_version")),
        "releaseUrl": _text(attributes.get("release_url")),
    }


def update_entries(hass: HomeAssistant) -> list[dict[str, Any]]:
    """Every update entity, with or without an update, in the order of their names."""
    states = sorted(hass.states.async_all(UPDATE_DOMAIN), key=lambda state: state.entity_id)
    return [update_entry(state) for state in states]


def build_report(
    *,
    integration_version: str,
    ha_version: str,
    installation_type: str | None,
    updates: list[dict[str, Any]],
    use: dict[str, Any] | None,
    created_at: datetime,
) -> dict[str, Any]:
    """A deckhand's report, holding only what Home Assistant has. "homeAssistant" is what tells the hub that this
    machine is Home Assistant: it is always there, even with no updates."""
    return {
        "deckhandVersion": integration_version,
        "createdAt": created_at.isoformat(),
        "use": use,
        "homeAssistant": {
            "version": ha_version,
            "installationType": installation_type,
            "updates": updates,
        },
    }


def changes_report(old_state: State | None, new_state: State | None) -> bool:
    """Whether a change to an update entity changes the report: one added or removed, or a version or link changed."""
    if old_state is None or new_state is None:
        return True
    return any(old_state.attributes.get(name) != new_state.attributes.get(name) for name in WATCHED_ATTRIBUTES)
