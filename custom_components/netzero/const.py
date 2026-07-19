"""Constants for the Netzero (Tesla Powerwall) integration."""

from __future__ import annotations

DOMAIN = "netzero"

CONF_SITE_ID = "site_id"

DEFAULT_SCAN_INTERVAL = 60
MIN_SCAN_INTERVAL = 30
MAX_SCAN_INTERVAL = 3600

ATTR_LIVE_STATUS = "live_status"
ATTR_WALL_CONNECTORS = "wall_connectors"

OPERATIONAL_MODES = ["autonomous", "self_consumption", "backup"]
ENERGY_EXPORT_MODES = ["pv_only", "battery_ok", "never"]
