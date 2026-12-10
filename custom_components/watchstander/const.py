"""Constants of the Watchstander integration."""

from datetime import timedelta
from typing import Final

DOMAIN: Final = "watchstander"

# The hub expects a machine to ask every minute; after three minutes without one it shows it as not heard from.
POLL_INTERVAL: Final = timedelta(minutes=1)

# A report every hour, as a deckhand sends one, besides the ones asked for and the ones after a change.
REPORT_INTERVAL: Final = timedelta(hours=1)

# At most one report a minute when update entities change (several often change together).
REPORT_COOLDOWN_SECONDS: Final = 60

# The first hub that understands a report from Home Assistant.
MINIMUM_HUB_VERSION: Final = (0, 27, 0)

UPDATE_DOMAIN: Final = "update"
