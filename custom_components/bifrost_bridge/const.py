"""Constants of the Bifrost Bridge."""

DOMAIN = "bifrost_bridge"
VERSION = "0.55.3"
CONF_INTERVAL = "interval"
APP_LINK_UID = "bridge_connected"  # the bridge's own entity: on while the app holds its Bluetooth subscription
ISSUE_API_CHANGED = "ha_api_changed"  # repair message when Home Assistant's Bluetooth objects change
