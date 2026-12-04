"""Boot the installed Home Assistant with the integration against a fake Fleet.

Used by the Canary workflow, which runs it against the newest Home Assistant on
PyPI. The test suite cannot do that: it depends on
pytest-homeassistant-custom-component, which pins an exact Home Assistant
release and lags behind new ones, and whose older releases fail to import on a
newer Home Assistant at all.

So this script sets up Home Assistant the way a user's install runs it, adds the
integration through its real config flow, and checks that it set up, created
its entities, and drew no deprecation reports or errors. It exits non-zero
otherwise.

Run from the repository root:

    python scripts/canary_smoke.py
"""

from __future__ import annotations

import asyncio
import logging
import socket
import sys
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from aiohttp import web

REPO = Path(__file__).resolve().parents[1]
DOMAIN = "fleetdm"
API = "/api/latest/fleet"


def _iso(hours_ago: float) -> str:
    when = datetime.now(UTC) - timedelta(hours=hours_ago)
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


def _host(host_id: int, name: str, *, encrypted: bool | None) -> dict[str, Any]:
    return {
        "id": host_id,
        "display_name": name,
        "hostname": name.lower().replace(" ", "-"),
        "computer_name": name,
        "platform": "darwin",
        "os_version": "macOS 26.1",
        "status": "online",
        "primary_ip": f"192.0.2.{host_id}",
        "hardware_model": "Mac16,1",
        "osquery_version": "5.20.0",
        "seen_time": _iso(0.1),
        "last_restarted_at": _iso(48),
        "last_enrolled_at": _iso(720),
        "gigs_disk_space_available": 200.0,
        "percent_disk_space_available": 40,
        "disk_encryption_enabled": encrypted,
        "issues": {"failing_policies_count": 0, "total_issues_count": 0},
    }


RESPONSES: dict[str, Any] = {
    "version": {"version": "4.96.0", "branch": "main", "revision": "canary"},
    "config": {
        "org_info": {"org_name": "Canary"},
        "license": {"tier": "free", "expiration": "0001-01-01T00:00:00Z"},
    },
    "host_summary": {
        "totals_hosts_count": 2,
        "online_count": 2,
        "offline_count": 0,
        "missing_30_days_count": 0,
        "mia_count": 0,
        "new_count": 0,
    },
    "policies": {
        "policies": [
            {
                "id": 1,
                "name": "Firewall enabled",
                "query": "SELECT 1;",
                "critical": True,
                "team_id": None,
                "platform": "darwin",
                "passing_host_count": 1,
                "failing_host_count": 1,
            }
        ]
    },
    "hosts": {
        "hosts": [
            _host(1, "Canary Laptop", encrypted=True),
            _host(2, "Canary Desktop", encrypted=False),
        ]
    },
    "activities": {"activities": []},
    "software/titles": {"count": 0, "software_titles": []},
    "os_versions": {"count": 0, "os_versions": []},
    "labels": {"labels": []},
}

# Entities that must exist and be available once setup finishes. Each covers a
# platform or a dynamic path: fleet sensors, per-host devices linked to the hub
# (where DeviceInfo changes bite), and the disk encryption entities.
EXPECTED = (
    "sensor.fleet_hosts_total",
    "sensor.fleet_hosts_without_disk_encryption",
    "binary_sensor.canary_laptop_disk_encryption",
    "binary_sensor.canary_desktop_online",
    "event.fleet_fleet_events",
)


class _Recorder(logging.Handler):
    """Collect what Home Assistant logs about the integration."""

    def __init__(self) -> None:
        super().__init__(logging.WARNING)
        self.problems: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        message = record.getMessage()
        mentions_us = DOMAIN in message or record.name.startswith(
            f"custom_components.{DOMAIN}"
        )
        if not mentions_us:
            return
        # Every custom integration draws this warning on load; it is not a fault.
        if "has not been tested by Home Assistant" in message:
            return
        self.problems.append(f"{record.levelname} {record.name}: {message}")


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port: int = sock.getsockname()[1]
        return port


async def _fake_fleet() -> tuple[web.AppRunner, str]:
    async def respond(request: web.Request) -> web.Response:
        if request.headers.get("Authorization") != "Bearer canary-token":
            return web.json_response({"message": "Authentication required"}, status=401)
        path = request.match_info["path"]
        if path not in RESPONSES:
            return web.json_response({"message": "not found"}, status=404)
        return web.json_response(RESPONSES[path])

    app = web.Application()
    app.router.add_get(API + "/{path:.+}", respond)
    runner = web.AppRunner(app)
    await runner.setup()
    port = _free_port()
    await web.TCPSite(runner, "127.0.0.1", port).start()
    return runner, f"http://127.0.0.1:{port}"


async def main() -> int:
    """Run the smoke test and return the process exit code."""
    from homeassistant import bootstrap
    from homeassistant.config_entries import ConfigEntryState
    from homeassistant.const import __version__
    from homeassistant.helpers import device_registry as dr
    from homeassistant.runner import RuntimeConfig

    print(f"Home Assistant {__version__}")
    fleet, fleet_url = await _fake_fleet()
    with tempfile.TemporaryDirectory() as config_dir:
        config = Path(config_dir)
        (config / "custom_components").mkdir()
        (config / "custom_components" / DOMAIN).symlink_to(
            REPO / "custom_components" / DOMAIN
        )
        (config / "configuration.yaml").write_text(
            "homeassistant:\n"
            "  name: Canary\n"
            "  time_zone: UTC\n"
            "http:\n"
            "  server_host: 127.0.0.1\n"
            f"  server_port: {_free_port()}\n"
        )

        hass = await bootstrap.async_setup_hass(RuntimeConfig(config_dir=config_dir))
        if hass is None:
            print("Home Assistant failed to set up.")
            return 1
        if hass.config.recovery_mode:
            # Custom integrations are never loaded in recovery mode, so every
            # check below would fail for a reason that has nothing to do with
            # the integration.
            print("Home Assistant started in recovery mode; see the log above.")
            await hass.async_stop()
            await fleet.cleanup()
            return 1
        recorder = _Recorder()
        logging.getLogger().addHandler(recorder)
        failures: list[str] = []
        try:
            await hass.async_start()
            result = await hass.config_entries.flow.async_init(
                DOMAIN, context={"source": "user"}
            )
            result = await hass.config_entries.flow.async_configure(
                result["flow_id"],
                {"url": fleet_url, "api_token": "canary-token", "verify_ssl": False},
            )
            if result["type"] != "create_entry":
                failures.append(f"config flow ended with {result}")
            await hass.async_block_till_done()

            entries = hass.config_entries.async_entries(DOMAIN)
            if not entries or any(
                entry.state is not ConfigEntryState.LOADED for entry in entries
            ):
                failures.append(f"config entries: {[e.state for e in entries]}")
            for entity_id in EXPECTED:
                state = hass.states.get(entity_id)
                # An event entity is unknown until its first event; that is fine.
                if state is None or state.state == "unavailable":
                    failures.append(f"{entity_id}: {state and state.state}")
            ours = sorted(
                entity_id
                for entity_id in hass.states.async_entity_ids()
                if entity_id.split(".")[1].startswith(("fleet_", "canary_"))
            )
            print(f"{len(ours)} entities set up:", *ours, sep="\n  ")

            # Host devices must hang off the hub, the DeviceInfo path that
            # Home Assistant has reshaped three times since 2026.9.
            devices = dr.async_entries_for_config_entry(
                dr.async_get(hass), entries[0].entry_id
            )
            hub_identifier = (DOMAIN, entries[0].entry_id)
            hub_ids = [d.id for d in devices if hub_identifier in d.identifiers]
            linked = [d.name for d in devices if hub_ids and d.via_device_id in hub_ids]
            print(f"Host devices linked to the hub: {sorted(linked)}")
            if len(linked) != 2:
                failures.append(f"expected 2 host devices on the hub, got {linked}")
        finally:
            await hass.async_stop()
            await fleet.cleanup()
            logging.getLogger().removeHandler(recorder)

    failures.extend(recorder.problems)
    for failure in failures:
        print(f"FAIL {failure}")
    if not failures:
        print("Canary passed.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
