"""Shared fixtures."""

from collections.abc import Generator
from unittest.mock import patch

import pytest

HUB = "http://192.0.2.10:8780"

FIGURES = {"kind": "host", "cpuNow": 4.5, "memoryTotal": 4_000_000_000, "memoryUsed": 1_000_000_000}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> Generator[None]:
    """Let Home Assistant load the integration from custom_components."""
    yield


@pytest.fixture
def figures() -> Generator[None]:
    """Fixed figures: no /proc, and no waiting a second for the first reading."""
    with patch("custom_components.watchstander.figures.MachineFigures.read", return_value=FIGURES):
        yield
