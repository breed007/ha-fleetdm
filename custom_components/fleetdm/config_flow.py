"""Config, options and reauth flows for the Fleet integration."""

from __future__ import annotations

import logging
from typing import Any, override
from urllib.parse import urlsplit

# Home Assistant 2026.10 replaced voluptuous with probatio, an API-compatible
# successor, and types flow schemas against it. Older releases only have
# voluptuous, so use whichever this version ships.
try:
    import probatio as vol
except ImportError:  # Home Assistant before 2026.10
    import voluptuous as vol  # type: ignore[no-redef]
from homeassistant.components import webhook
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import (
    FleetAuthError,
    FleetClient,
    FleetConnectionError,
    FleetError,
    normalize_url,
)
from .const import (
    CONF_ACTIVITY_EVENTS,
    CONF_API_TOKEN,
    CONF_INVENTORY_INTERVAL,
    CONF_LABEL_SENSORS,
    CONF_MISSING_AFTER_HOURS,
    CONF_NEW_WEBHOOK_URL,
    CONF_PER_HOST_ENTITIES,
    CONF_REDACT_HOSTNAMES,
    CONF_SUMMARY_INTERVAL,
    CONF_URL,
    CONF_VERIFY_SSL,
    CONF_VULNERABILITY_SENSORS,
    CONF_WEBHOOK_ID,
    CONF_WEBHOOK_LOCAL_ONLY,
    CONF_WEBHOOKS,
    DEFAULT_ACTIVITY_EVENTS,
    DEFAULT_INVENTORY_INTERVAL,
    DEFAULT_LABEL_SENSORS,
    DEFAULT_MISSING_AFTER_HOURS,
    DEFAULT_PER_HOST_ENTITIES,
    DEFAULT_REDACT_HOSTNAMES,
    DEFAULT_SUMMARY_INTERVAL,
    DEFAULT_VERIFY_SSL,
    DEFAULT_VULNERABILITY_SENSORS,
    DEFAULT_WEBHOOK_LOCAL_ONLY,
    DEFAULT_WEBHOOKS,
    DOMAIN,
    MAX_INVENTORY_INTERVAL,
    MAX_MISSING_AFTER_HOURS,
    MAX_SUMMARY_INTERVAL,
    MIN_INVENTORY_INTERVAL,
    MIN_MISSING_AFTER_HOURS,
    MIN_SUMMARY_INTERVAL,
    PER_HOST_CHOICES,
    PER_HOST_OFF,
    PER_HOST_ON,
)
from .webhook_handler import async_webhook_url

_LOGGER = logging.getLogger(__name__)

STEP_USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_URL): TextSelector(
            TextSelectorConfig(type=TextSelectorType.URL)
        ),
        vol.Required(CONF_API_TOKEN): TextSelector(
            TextSelectorConfig(type=TextSelectorType.PASSWORD)
        ),
        vol.Required(CONF_VERIFY_SSL, default=DEFAULT_VERIFY_SSL): BooleanSelector(),
    }
)

STEP_REAUTH_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_API_TOKEN): TextSelector(
            TextSelectorConfig(type=TextSelectorType.PASSWORD)
        ),
    }
)


async def _async_validate(
    hass: HomeAssistant, url: str, token: str, verify_ssl: bool
) -> str:
    """Validate credentials against Fleet and return the normalized base URL.

    Raises the API exception types unchanged so callers can map them to form
    errors.
    """
    base_url = normalize_url(url)
    session = async_get_clientsession(hass, verify_ssl=verify_ssl)
    client = FleetClient(session, base_url, token)
    await client.async_get_version()
    return base_url


class FleetConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the Fleet config flow."""

    VERSION = 1
    MINOR_VERSION = 2

    @override
    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Collect the Fleet URL and API token."""
        errors: dict[str, str] = {}

        if user_input is not None:
            try:
                base_url = await _async_validate(
                    self.hass,
                    user_input[CONF_URL],
                    user_input[CONF_API_TOKEN],
                    user_input[CONF_VERIFY_SSL],
                )
            except FleetAuthError:
                errors["base"] = "invalid_auth"
            except (FleetConnectionError, ValueError):
                errors["base"] = "cannot_connect"
            except FleetError:
                errors["base"] = "unknown"
            except Exception:
                _LOGGER.exception("Unexpected error validating Fleet connection")
                errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(base_url)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=urlsplit(base_url).hostname or "Fleet",
                    data={
                        **user_input,
                        CONF_URL: base_url,
                        CONF_WEBHOOK_ID: webhook.async_generate_id(),
                    },
                )

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                STEP_USER_SCHEMA, user_input
            ),
            errors=errors,
        )

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> ConfigFlowResult:
        """Handle a token that Fleet has started rejecting."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Prompt for a replacement API token."""
        errors: dict[str, str] = {}
        reauth_entry = self._get_reauth_entry()

        if user_input is not None:
            try:
                await _async_validate(
                    self.hass,
                    reauth_entry.data[CONF_URL],
                    user_input[CONF_API_TOKEN],
                    reauth_entry.data.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL),
                )
            except FleetAuthError:
                errors["base"] = "invalid_auth"
            except (FleetConnectionError, ValueError):
                errors["base"] = "cannot_connect"
            except FleetError:
                errors["base"] = "unknown"
            except Exception:
                _LOGGER.exception("Unexpected error validating Fleet connection")
                errors["base"] = "unknown"
            else:
                return self._async_update_and_finish(
                    reauth_entry,
                    {CONF_API_TOKEN: user_input[CONF_API_TOKEN]},
                    "reauth_successful",
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=STEP_REAUTH_SCHEMA,
            errors=errors,
            description_placeholders={"url": reauth_entry.data[CONF_URL]},
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Update connection settings without deleting the entry.

        This is the supported path for planned API token rotation, where the old
        token still works and there is no 401 to trigger reauth.
        """
        errors: dict[str, str] = {}
        entry = self._get_reconfigure_entry()

        if user_input is not None:
            try:
                base_url = await _async_validate(
                    self.hass,
                    user_input[CONF_URL],
                    user_input[CONF_API_TOKEN],
                    user_input[CONF_VERIFY_SSL],
                )
            except FleetAuthError:
                errors["base"] = "invalid_auth"
            except (FleetConnectionError, ValueError):
                errors["base"] = "cannot_connect"
            except FleetError:
                errors["base"] = "unknown"
            except Exception:
                _LOGGER.exception("Unexpected error validating Fleet connection")
                errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(base_url)
                # Repointing an existing entry at a different Fleet server would
                # silently orphan its entities and drift history.
                self._abort_if_unique_id_mismatch(reason="wrong_server")
                return self._async_update_and_finish(
                    entry,
                    {**user_input, CONF_URL: base_url},
                    "reconfigure_successful",
                )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                STEP_USER_SCHEMA,
                user_input
                or {
                    CONF_URL: entry.data[CONF_URL],
                    CONF_VERIFY_SSL: entry.data.get(
                        CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL
                    ),
                },
            ),
            errors=errors,
        )

    @callback
    def _async_update_and_finish(
        self, entry: ConfigEntry, data_updates: dict[str, Any], reason: str
    ) -> ConfigFlowResult:
        """Save new connection details and reload the entry exactly once.

        A loaded entry has an update listener that reloads it on any change, so
        async_update_reload_and_abort reloaded it twice, and Home Assistant
        2026.11 warns about that combination ahead of changing it in 2026.12.
        An entry whose setup failed, such as on the rejected token that started
        this reauth, never registered the listener, so it is reloaded here.
        """
        self.hass.config_entries.async_update_entry(
            entry, data={**entry.data, **data_updates}
        )
        if not entry.update_listeners:
            self.hass.config_entries.async_schedule_reload(entry.entry_id)
        return self.async_abort(reason=reason)

    @staticmethod
    @callback
    @override
    def async_get_options_flow(config_entry: ConfigEntry) -> FleetOptionsFlow:
        """Return the options flow handler."""
        return FleetOptionsFlow()


class FleetOptionsFlow(OptionsFlow):
    """Handle Fleet integration options."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the options."""
        if user_input is not None:
            submitted = dict(user_input)
            if submitted.pop(CONF_NEW_WEBHOOK_URL, False):
                # Retires a URL that has leaked: the old one stops working the
                # moment this saves. Data and options change in one update, so
                # the entry reloads once with the new ID registered, and the
                # options saved below are then already in place.
                self.hass.config_entries.async_update_entry(
                    self.config_entry,
                    data={
                        **self.config_entry.data,
                        CONF_WEBHOOK_ID: webhook.async_generate_id(),
                    },
                    options=submitted,
                )
            return self.async_create_entry(data=submitted)

        options = self.config_entry.options

        host_count = 0
        runtime = getattr(self.config_entry, "runtime_data", None)
        if runtime is not None and runtime.inventory.data is not None:
            host_count = len(runtime.inventory.data.hosts)

        # Tri-state, and it must round-trip unchanged. When this was a boolean
        # with a computed default, saving the form to change anything at all
        # wrote an explicit value and silently disabled the size rule forever.
        stored = options.get(CONF_PER_HOST_ENTITIES, DEFAULT_PER_HOST_ENTITIES)
        if isinstance(stored, bool):  # migrated from a pre-0.4 entry
            stored = PER_HOST_ON if stored else PER_HOST_OFF

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_SUMMARY_INTERVAL,
                    default=options.get(
                        CONF_SUMMARY_INTERVAL, DEFAULT_SUMMARY_INTERVAL
                    ),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=MIN_SUMMARY_INTERVAL,
                        max=MAX_SUMMARY_INTERVAL,
                        step=1,
                        unit_of_measurement="s",
                        mode=NumberSelectorMode.BOX,
                    )
                ),
                vol.Required(
                    CONF_INVENTORY_INTERVAL,
                    default=options.get(
                        CONF_INVENTORY_INTERVAL, DEFAULT_INVENTORY_INTERVAL
                    ),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=MIN_INVENTORY_INTERVAL,
                        max=MAX_INVENTORY_INTERVAL,
                        step=1,
                        unit_of_measurement="s",
                        mode=NumberSelectorMode.BOX,
                    )
                ),
                vol.Required(CONF_PER_HOST_ENTITIES, default=stored): SelectSelector(
                    SelectSelectorConfig(
                        options=PER_HOST_CHOICES,
                        mode=SelectSelectorMode.DROPDOWN,
                        translation_key="per_host_entities",
                    )
                ),
                vol.Required(
                    CONF_MISSING_AFTER_HOURS,
                    default=options.get(
                        CONF_MISSING_AFTER_HOURS, DEFAULT_MISSING_AFTER_HOURS
                    ),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=MIN_MISSING_AFTER_HOURS,
                        max=MAX_MISSING_AFTER_HOURS,
                        step=1,
                        unit_of_measurement="h",
                        mode=NumberSelectorMode.BOX,
                    )
                ),
                vol.Required(
                    CONF_VULNERABILITY_SENSORS,
                    default=options.get(
                        CONF_VULNERABILITY_SENSORS, DEFAULT_VULNERABILITY_SENSORS
                    ),
                ): BooleanSelector(),
                vol.Required(
                    CONF_LABEL_SENSORS,
                    default=options.get(CONF_LABEL_SENSORS, DEFAULT_LABEL_SENSORS),
                ): BooleanSelector(),
                vol.Required(
                    CONF_ACTIVITY_EVENTS,
                    default=options.get(CONF_ACTIVITY_EVENTS, DEFAULT_ACTIVITY_EVENTS),
                ): BooleanSelector(),
                vol.Required(
                    CONF_REDACT_HOSTNAMES,
                    default=options.get(
                        CONF_REDACT_HOSTNAMES, DEFAULT_REDACT_HOSTNAMES
                    ),
                ): BooleanSelector(),
                vol.Required(
                    CONF_WEBHOOKS,
                    default=options.get(CONF_WEBHOOKS, DEFAULT_WEBHOOKS),
                ): BooleanSelector(),
                vol.Required(
                    CONF_WEBHOOK_LOCAL_ONLY,
                    default=options.get(
                        CONF_WEBHOOK_LOCAL_ONLY, DEFAULT_WEBHOOK_LOCAL_ONLY
                    ),
                ): BooleanSelector(),
                vol.Optional(CONF_NEW_WEBHOOK_URL, default=False): BooleanSelector(),
            }
        )

        return self.async_show_form(
            step_id="init",
            data_schema=schema,
            description_placeholders={
                "host_count": str(host_count),
                "webhook_url": async_webhook_url(
                    self.hass, self.config_entry.data[CONF_WEBHOOK_ID]
                ),
            },
        )
