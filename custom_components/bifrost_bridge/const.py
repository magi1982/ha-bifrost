"""Constants of the Bifrost Bridge."""

DOMAIN = "bifrost_bridge"
VERSION = "1.2.1"
CONF_INTERVAL = "interval"
CONF_CARD_NAMES = "card_names"  # 1.2.1: every user sees names on the dashboard card (default: on)
APP_LINK_UID = "bridge_connected"  # the bridge's own entity: on while the app holds its Bluetooth subscription
ISSUE_API_CHANGED = "ha_api_changed"  # repair message when Home Assistant's Bluetooth objects change
