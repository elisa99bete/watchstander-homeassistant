"""The report: Home Assistant's version and every update entity."""

from datetime import UTC, datetime

from homeassistant.core import HomeAssistant, State

from custom_components.watchstander.report import build_report, changes_report, update_entries

MONDAY = datetime(2026, 11, 23, 3, 0, tzinfo=UTC)

ADD_ON = {
    "friendly_name": "Example add-on",
    "installed_version": "1.0.0",
    "latest_version": "1.0.1",
    "skipped_version": None,
    "release_url": "https://example.org/release/1.0.1",
    "title": "Example",
}


async def test_every_update_entity_with_its_versions(hass: HomeAssistant) -> None:
    hass.states.async_set("update.example_add_on", "on", ADD_ON)
    hass.states.async_set("update.another_update", "off", {"installed_version": "2.0", "latest_version": "2.0"})
    hass.states.async_set("update.gone", "unavailable", {})
    hass.states.async_set("sensor.example", "1.0.0", {"installed_version": "1.0.0"})

    assert update_entries(hass) == [
        {
            "entityId": "update.another_update",
            "title": None,
            "installedVersion": "2.0",
            "latestVersion": "2.0",
            "skippedVersion": None,
            "releaseUrl": None,
        },
        {
            "entityId": "update.example_add_on",
            "title": "Example add-on",
            "installedVersion": "1.0.0",
            "latestVersion": "1.0.1",
            "skippedVersion": None,
            "releaseUrl": "https://example.org/release/1.0.1",
        },
        {
            "entityId": "update.gone",
            "title": None,
            "installedVersion": None,
            "latestVersion": None,
            "skippedVersion": None,
            "releaseUrl": None,
        },
    ]


def test_the_report_says_it_comes_from_home_assistant_even_with_no_updates() -> None:
    report = build_report(
        integration_version="0.1.0",
        ha_version="2026.12.1",
        installation_type="Home Assistant OS",
        updates=[],
        use={"kind": "host", "cpuNow": 3.5},
        created_at=MONDAY,
    )

    assert report == {
        "deckhandVersion": "0.1.0",
        "createdAt": "2026-11-23T03:00:00+00:00",
        "use": {"kind": "host", "cpuNow": 3.5},
        "homeAssistant": {"version": "2026.12.1", "installationType": "Home Assistant OS", "updates": []},
    }


def test_only_a_change_of_what_the_hub_reads_asks_for_a_report() -> None:
    before = State("update.example_add_on", "on", ADD_ON)

    assert changes_report(None, before)                     # a new entity
    assert changes_report(before, None)                     # one removed
    assert changes_report(before, State("update.example_add_on", "off", {**ADD_ON, "installed_version": "1.0.1"}))
    assert changes_report(before, State("update.example_add_on", "off", {**ADD_ON, "skipped_version": "1.0.1"}))
    assert not changes_report(before, State("update.example_add_on", "on", {**ADD_ON, "in_progress": True}))
