"""Constants for the Fleet integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "fleetdm"

# Config entry keys
CONF_URL: Final = "url"
CONF_API_TOKEN: Final = "api_token"
CONF_VERIFY_SSL: Final = "verify_ssl"
# Generated once per entry, whether or not webhooks are turned on, so the URL
# shown in the options form never changes underneath a Fleet already using it.
CONF_WEBHOOK_ID: Final = "webhook_id"

# Options keys
CONF_SUMMARY_INTERVAL: Final = "summary_interval"
CONF_INVENTORY_INTERVAL: Final = "inventory_interval"
CONF_PER_HOST_ENTITIES: Final = "per_host_entities"
CONF_VULNERABILITY_SENSORS: Final = "vulnerability_sensors"
CONF_LABEL_SENSORS: Final = "label_sensors"
CONF_ACTIVITY_EVENTS: Final = "activity_events"
CONF_MISSING_AFTER_HOURS: Final = "missing_after_hours"
CONF_REDACT_HOSTNAMES: Final = "redact_hostnames_in_diagnostics"
CONF_WEBHOOKS: Final = "webhooks"
CONF_WEBHOOK_LOCAL_ONLY: Final = "webhook_local_only"
# A one-shot action in the options form, never stored as an option.
CONF_NEW_WEBHOOK_URL: Final = "new_webhook_url"

# Option defaults
DEFAULT_SUMMARY_INTERVAL: Final = 60
DEFAULT_INVENTORY_INTERVAL: Final = 300
DEFAULT_VERIFY_SSL: Final = True
DEFAULT_VULNERABILITY_SENSORS: Final = True
DEFAULT_LABEL_SENSORS: Final = True
# Off by default: an active Fleet writes a lot of audit entries, and most
# of them are not something anyone wants an automation trigger for.
DEFAULT_ACTIVITY_EVENTS: Final = False
DEFAULT_MISSING_AFTER_HOURS: Final = 24
DEFAULT_REDACT_HOSTNAMES: Final = True
# Off until asked for: an endpoint nothing posts to is attack surface for no
# benefit. Fleet does not sign its webhooks, so the only credential is the
# unguessable webhook ID, and by default only the local network may use it.
DEFAULT_WEBHOOKS: Final = False
DEFAULT_WEBHOOK_LOCAL_ONLY: Final = True

# Option bounds (enforced by the options flow schema)
MIN_SUMMARY_INTERVAL: Final = 30
MAX_SUMMARY_INTERVAL: Final = 3600
MIN_INVENTORY_INTERVAL: Final = 60
MAX_INVENTORY_INTERVAL: Final = 86400
MIN_MISSING_AFTER_HOURS: Final = 1
MAX_MISSING_AFTER_HOURS: Final = 720

# Fleet size above which per-host entities must be opted into explicitly.
PER_HOST_ENTITY_THRESHOLD: Final = 50

# Per-host entities are tri-state rather than a plain toggle. A boolean forced
# the options form to write an explicit value every time it was saved for any
# reason, which permanently disabled the size rule as a side effect of changing
# an unrelated setting.
PER_HOST_AUTO: Final = "auto"
PER_HOST_ON: Final = "on"
PER_HOST_OFF: Final = "off"
PER_HOST_CHOICES: Final = [PER_HOST_AUTO, PER_HOST_ON, PER_HOST_OFF]
DEFAULT_PER_HOST_ENTITIES: Final = PER_HOST_AUTO

# Bus event types. Fired alongside the `event` entity so that automations can
# trigger on a plain `event` trigger with a full payload.
EVENT_POLICY_FAILING: Final = "fleetdm_policy_failing"
EVENT_POLICY_RECOVERED: Final = "fleetdm_policy_recovered"
EVENT_HOST_ENROLLED: Final = "fleetdm_host_enrolled"
EVENT_HOST_MISSING: Final = "fleetdm_host_missing"
EVENT_ACTIVITY: Final = "fleetdm_activity"
EVENT_POLICY_HOSTS_FAILING: Final = "fleetdm_policy_hosts_failing"

# `event` entity event types.
EVENT_TYPE_POLICY_NEWLY_FAILING: Final = "policy_newly_failing"
EVENT_TYPE_POLICY_RECOVERED: Final = "policy_recovered"
EVENT_TYPE_HOST_ENROLLED: Final = "host_enrolled"
EVENT_TYPE_HOST_WENT_MISSING: Final = "host_went_missing"
# One generic type rather than an enumeration of Fleet's audit taxonomy,
# which changes between releases. The specific type travels in the payload.
EVENT_TYPE_ACTIVITY: Final = "fleet_activity"
# Only from Fleet's failing policies webhook: polling sees per-policy counts,
# never which hosts changed.
EVENT_TYPE_POLICY_HOSTS_FAILING: Final = "policy_hosts_failing"

EVENT_TYPES: Final = [
    EVENT_TYPE_POLICY_NEWLY_FAILING,
    EVENT_TYPE_POLICY_RECOVERED,
    EVENT_TYPE_HOST_ENROLLED,
    EVENT_TYPE_HOST_WENT_MISSING,
    EVENT_TYPE_ACTIVITY,
    EVENT_TYPE_POLICY_HOSTS_FAILING,
]

# Where an event came from, carried in its payload.
EVENT_SOURCE_POLL: Final = "poll"
EVENT_SOURCE_WEBHOOK: Final = "webhook"

# Dispatcher signals, formatted with the config entry ID. Webhook deliveries
# reach entities this way rather than through a coordinator update, because
# pushing data into a coordinator resets its polling schedule, and a busy
# activity feed would then postpone the next poll indefinitely.
SIGNAL_FLEET_EVENT: Final = f"{DOMAIN}_event_{{entry_id}}"
SIGNAL_WEBHOOK_RECEIVED: Final = f"{DOMAIN}_webhook_received_{{entry_id}}"

# Storage for drift state, so events survive a Home Assistant restart without
# either re-firing for already-failing policies or losing transitions that
# happened while Home Assistant was down.
STORAGE_VERSION: Final = 1
STORAGE_KEY_TEMPLATE: Final = f"{DOMAIN}.drift.{{entry_id}}"
STORAGE_KEY_INVENTORY_TEMPLATE: Final = f"{DOMAIN}.inventory.{{entry_id}}"

# Fleet's activity type for a host enrolling. The spec for this integration
# assumed "host_enrolled"; a live 4.x server actually emits "fleet_enrolled".
# Both are accepted so the event works across Fleet versions.
ACTIVITY_TYPES_HOST_ENROLLED: Final = frozenset({"fleet_enrolled", "host_enrolled"})

MANUFACTURER: Final = "Fleet Device Management"

# Linked from repair issues. Translation strings may not contain URLs, so this
# travels as the issue's "learn more" link instead.
ISSUE_TRACKER_URL: Final = "https://github.com/breed007/ha-fleetdm/issues"
