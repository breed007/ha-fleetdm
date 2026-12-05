# Fleet for Home Assistant

<!-- ha-marketplace:exclude-start -->
[![Tests](https://github.com/breed007/ha-fleetdm/actions/workflows/pytest.yml/badge.svg)](https://github.com/breed007/ha-fleetdm/actions/workflows/pytest.yml)
[![Validate](https://github.com/breed007/ha-fleetdm/actions/workflows/validate.yml/badge.svg)](https://github.com/breed007/ha-fleetdm/actions/workflows/validate.yml)
[![Home Assistant Marketplace](https://img.shields.io/badge/Home%20Assistant-Marketplace-41BDF5.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=breed007&repository=ha-fleetdm&category=integration)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
<!-- ha-marketplace:exclude-end -->

Bring your endpoint security posture into Home Assistant: which hosts are online,
which policies are failing, and get notified the moment compliance drifts —
instead of at your next manual [Fleet](https://fleetdm.com) review.

This is a custom integration for Fleet, the open-source
osquery-based device management platform. It is read-only by design.

**Requires Home Assistant 2025.2.0 or later.** CI tests against the two most
recent Home Assistant releases plus that floor.

> Fleet-level counts, per-policy compliance, per-host devices with disk,
> encryption and agent detail, vulnerable software, per-label host counts, an
> OS-version rollup, events for compliance drift, host enrollment and hosts
> going missing, and [ready-made automations](#blueprints) for all of them.
> See [Roadmap](#roadmap) for what's next.

---

## What you get

| Entity | Type | What it tells you |
|---|---|---|
| `sensor.fleet_hosts_online` | sensor | Hosts that have checked in recently |
| `sensor.fleet_hosts_offline` | sensor | Hosts that have not checked in recently |
| `sensor.fleet_hosts_missing` | sensor | Hosts unseen for more than 30 days |
| `sensor.fleet_hosts_new` | sensor | Hosts enrolled in the last 24 hours |
| `sensor.fleet_hosts_total` | sensor | Total enrolled hosts |
| `sensor.fleet_policies_failing` | sensor | How many policies have at least one failing host. Attributes list them, worst first |
| `binary_sensor.fleet_compliance` | binary_sensor (`problem`) | Your headline "is anything wrong" sensor — see [Free vs Premium](#free-vs-premium) |
| `binary_sensor.fleet_<policy_name>` | binary_sensor (`problem`) | One per global policy. `on` = at least one host failing |
| `sensor.fleet_<policy_name>_failing_hosts` | sensor | Failing host count per policy, for graphing. **Disabled by default** |
| `sensor.fleet_vulnerable_software` | sensor | Software titles with known CVEs. Attribute lists the most widespread |
| `sensor.fleet_label_<name>` | sensor | Hosts matching each Fleet label. Built-in labels are **disabled by default** |
| `sensor.fleet_hosts_on_vulnerable_os` | sensor | Hosts running an OS version with known CVEs. Attribute lists the full OS spread |
| `sensor.fleet_hosts_without_disk_encryption` | sensor | Hosts reporting an unencrypted disk, named in an attribute. Needs Fleet 4.93+ |
| `event.fleet_fleet_events` | event | Timeline of compliance and host events |
| `sensor.fleet_last_webhook_received` | sensor (`timestamp`) | When Fleet last reached Home Assistant. Only with [webhooks](#webhooks-optional) on |

### Per host

Each enrolled host becomes its own device, linked to the Fleet hub, with a
`configuration_url` that opens that host in Fleet.

| Entity | Type | What it tells you |
|---|---|---|
| `binary_sensor.<host>_online` | binary_sensor (`connectivity`) | Whether Fleet has heard from it recently |
| `binary_sensor.<host>_missing` | binary_sensor (`problem`) | Unseen longer than your configured window |
| `sensor.<host>_failing_policies` | sensor | How many policies this host fails |
| `binary_sensor.<host>_disk_encryption` | binary_sensor | FileVault, BitLocker or LUKS. `on` = encrypted. Needs Fleet 4.93+ |
| `sensor.<host>_disk_free` | sensor (`%`) | Free disk space |
| `sensor.<host>_last_restarted` | sensor (`timestamp`) | Boot time. **Disabled by default** |
| `sensor.<host>_disk_free_space` | sensor (`GB`) | Free disk in gigabytes. **Disabled by default** |
| `sensor.<host>_osquery_version` | sensor | Agent build, diagnostic. **Disabled by default** |
| `sensor.<host>_mdm_status` | sensor | MDM enrollment, diagnostic. **Disabled by default** |

Per-host entities default to **Auto**: on for fleets of 50 hosts or fewer, off
above that, so adding the integration to a large fleet cannot create thousands
of entities by surprise. A fleet that grows past 50 while set to Auto will have
its per-host entities removed — set the option to **Always** to keep them.
Their devices go with them, so a large fleet is not left with dozens of empty
devices.

Disk encryption needs **Fleet 4.93 or later**, which added it to the host list
the integration already reads. On older servers those entities are not
created; they appear by themselves once Fleet is upgraded. Earlier Fleet
releases only report it per host, which would cost a request per host on every
cycle.

Every policy entity carries `passing_host_count`, `failing_host_count`,
`critical`, `platform`, `resolution` and `host_count_updated_at` as attributes.

All entities hang off a single **Fleet** hub device whose `configuration_url`
links straight back to your Fleet server.

<img src="docs/images/device-page.png" alt="The Fleet device page in Home Assistant, showing host counts and per-policy compliance sensors" width="720">

*A real 14-host fleet: host counts alongside one problem sensor per global
policy, each named after the policy in Fleet.*

---

## Installation

### Home Assistant Marketplace (recommended)

On Home Assistant 2026.11 and later, Fleet is in the built-in Marketplace,
which replaced HACS and carries the same catalog. There is no repository to
add.

<!-- ha-marketplace:exclude-start -->
[![Open in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=breed007&repository=ha-fleetdm&category=integration)

1. **Settings → Marketplace**, search for **Fleet** and open it, or use the
   button above.
2. **Install**, then restart Home Assistant when the repair asks you to.
<!-- ha-marketplace:exclude-end -->
3. **Settings → Devices & Services → Add Integration → Fleet**.

A new release can take several hours to appear as an update: the catalog is
rebuilt every few hours, and Home Assistant reads it every six.

If you upgraded from a version with HACS, Fleet moved over to the Marketplace
on its own, along with its update entity.

### HACS (Home Assistant before 2026.11)

<!-- ha-marketplace:exclude-start -->
[![Open in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=breed007&repository=ha-fleetdm&category=integration)
<!-- ha-marketplace:exclude-end -->

In HACS, search for **Fleet**, **Download**, restart Home Assistant, then add
the integration as above.

### Manual

Copy `custom_components/fleetdm/` into your Home Assistant `config/custom_components/`
directory and restart.

---

## Creating an API token (do this first)

Do **not** use your own user account's token. It is tied to your UI session and
carries far more privilege than this integration needs. Create a dedicated
API-only user instead:

```bash
fleetctl user create --name "Home Assistant" --email ha@example.com --api-only --global-role observer
```

`fleetctl` prints an API token. That token is what you paste into the config
flow. API-only user tokens are **not** invalidated when you log out of the Fleet
web UI, which is exactly what you want for an unattended integration.

### Least privilege

| Role | Works? | Notes |
|---|---|---|
| **Observer** | ✅ **Recommended** | Everything works. This is all the integration needs |
| Observer+ | ✅ | No additional benefit for this integration |
| Maintainer / Admin | ✅ | **Unnecessary.** Do not use — it grants host-modifying and script-execution rights this integration never exercises |

The integration issues `GET` requests only, against these endpoints:
`/version`, `/config`, `/host_summary`, the policies route, `/hosts`,
`/software/titles`, `/os_versions`, `/labels` and `/activities`. It has no code
path that writes to Fleet, runs queries, or touches hosts.

If your Observer token cannot read `/config` (used only to detect your license
tier), the integration logs one informational message and continues in Free-tier
mode. It does not fail setup.

### Token rotation

Fleet API-only tokens do not expire on their own. To rotate:

1. Create a new API-only user (or reset the existing one's token with
   `fleetctl user password_reset`).
2. In Home Assistant, **Settings → Devices & Services → Fleet → ⋮ → Reconfigure**,
   or wait for the integration to detect the rejected token and prompt you.
3. Delete the old user in Fleet.

If Fleet ever returns `401`, the integration raises a reauth prompt rather than
silently going stale.

---

## Configuration

<img src="docs/images/config-flow.png" alt="The Fleet setup dialog in Home Assistant, with fields for server URL, API token and SSL verification" width="480">

| Field | Notes |
|---|---|
| **Fleet server URL** | e.g. `https://fleet.example.com`. Trailing slashes and a missing scheme are normalized, so you cannot accidentally add the same server twice |
| **API token** | The API-only user token from above |
| **Verify SSL certificate** | Leave on unless your Fleet server uses a self-signed certificate |

If Fleet is reachable by both hostname and IP, **use the hostname**. A
certificate issued for the hostname will fail verification when you connect by
IP, and turning verification off to work around that is the wrong fix.

### Options

**Settings → Devices & Services → Fleet → Configure**

| Option | Default | Notes |
|---|---|---|
| Update interval | 60 s | Host counts and policy compliance. Range 30–3600 s |
| Inventory update interval | 300 s | Host list and vulnerable software — the expensive call. Range 60–86400 s |
| Create entities for each host | auto | On for ≤ 50 hosts. Set it explicitly to override |
| Treat a host as missing after | 24 h | Independent of Fleet's own 30-day missing bucket |
| Vulnerable software sensor | on | Turn off to skip the software query entirely |
| Label host-count sensors | on | One per label. Fleet's built-ins are created but disabled |
| Fleet activity events | off | Fire an event for every audit entry. Noisy on an active Fleet |
| Redact hostnames in diagnostics | on | See [Diagnostics](#diagnostics) |
| Accept webhooks from Fleet | off | See [Webhooks](#webhooks-optional). The form shows the URL to give Fleet |
| Only accept webhooks from the local network | on | Turn off only if Fleet posts from outside your network |
| Generate a new webhook URL | off | One-shot: replaces the webhook URL on save and retires the old one. See [Security](#security) |

---

## How fresh is this data, really?

**Important, and easy to get wrong.** Fleet's host status is *check-in
freshness*, not a live ping. A host is "online" if its osquery agent has
reported within the expected interval — it is not a reachability test.

Two separate delays stack up:

1. **osquery check-in interval.** Your agents report on their own schedule,
   commonly 10–60 minutes for policy data.
2. **Fleet's policy count recomputation.** `passing_host_count` and
   `failing_host_count` are recomputed periodically, not per request. Every
   policy entity exposes `host_count_updated_at` so you can see exactly how
   stale the numbers are.

Polling Home Assistant faster than your osquery interval does not make the data
fresher — it just adds load. The 60 second default is about *reacting promptly
to a change Fleet has already computed*, not about sub-minute detection. If your
agents check in every 15 minutes, expect drift notifications up to ~15 minutes
after the fact.

---

## Compliance drift events

This is the feature worth installing for. When a policy crosses between passing
and failing, the integration fires an event — **once per transition**, not once
per poll.

Two surfaces, both fired together:

- **Bus events** — `fleetdm_policy_failing`, `fleetdm_policy_recovered`,
  `fleetdm_host_enrolled`, `fleetdm_host_missing`, and (opt-in)
  `fleetdm_activity`. **Use these for automations.** Each carries a full
  payload.

  `fleetdm_activity` covers the rest of Fleet's audit feed — script runs,
  logins, policy edits. It carries the Fleet activity type in
  `trigger.event.data.activity_type` rather than becoming its own Home
  Assistant event type, because Fleet's audit taxonomy grows between releases
  and enumerating it here would mean new types silently going nowhere.
- **`event.fleet_fleet_events`** — a UI/history timeline. Because an event
  entity holds one event at a time, prefer the bus events when several policies
  may flip in the same poll.

Bus event payload:

```yaml
entry_id: 01JABCDEF...
policy_id: 2
policy_name: Windows disks encrypted
description: Checks if the hard disk is encrypted on Windows devices
resolution: Turn on BitLocker
platform: windows
critical: true
failing_host_count: 2
passing_host_count: 3
host_count_updated_at: "2025-01-20T15:23:57Z"
```

### Behavior you can rely on

- **No storm on first setup.** Adding the integration to a fleet that already
  has failing policies fires nothing. The first poll silently establishes a
  baseline; the entity states are correct immediately, only the notifications
  are withheld.
- **No duplicates across restarts.** The baseline is persisted, so restarting
  Home Assistant does not re-notify you about policies that were already failing.
- **No lost transitions.** If a policy starts failing while Home Assistant is
  down, you get the event on the next start.
- **Deleting a failing policy is not a recovery.** It is dropped silently rather
  than firing a misleading "recovered" event.

**Host events follow the same rules.** Adding the integration does not fire an
enrollment event for every host already in the activity feed, nor a missing event
for every host that is already stale. A host deleted from Fleet is treated as
gone, not as newly missing.

---

## Webhooks (optional)

Polling means an enrollment can take up to one inventory interval (5 minutes
by default) to reach Home Assistant. Fleet can push instead. With webhooks on,
the integration accepts two of Fleet's webhooks:

| Fleet webhook | What you get | How fast |
|---|---|---|
| **Activities** | `fleetdm_host_enrolled`, and `fleetdm_activity` if activity events are on | Seconds |
| **Failing policies** | `fleetdm_policy_hosts_failing`, naming *which hosts* started failing a policy. Polling only ever sees counts | Fleet's webhook interval, **24 hours by default** |

**Polling carries on alongside, and nothing fires twice.** Fleet does not retry
a failed delivery, so anything it sends while Home Assistant is restarting is
lost. The next poll picks those up. Activities that arrive both ways are
matched and fire once, whichever arrives first. Events carry `source: webhook`
or `source: poll`, and a pushed activity has no `activity_id`, because Fleet
assigns the ID after sending.

### Setting it up

1. **Settings → Devices & Services → Fleet → Configure.** Turn on **Accept
   webhooks from Fleet** and save. Open the form again and copy the URL from
   its description.
2. **Activities:** in Fleet, go to **Dashboard**, and on the **Activity** card
   open its automations. Enable them and paste the URL as the destination.
3. **Failing policies:** in Fleet, go to **Policies → Manage automations**,
   choose **Webhook** under the other workflows, paste the URL, and tick the
   policies to report on.
4. Check **`sensor.fleet_last_webhook_received`**. It updates on every delivery,
   including ones that fire no event, so it tells you whether Fleet is getting
   through.

Fleet runs the failing policies webhook on its global webhook interval,
`webhook_settings.interval`, which defaults to `24h`. Shorten it with GitOps or
the Fleet API if daily is too slow. Pointing Fleet's other webhooks, such as
vulnerabilities or host status, at the same URL is harmless: they are
acknowledged and ignored.

### When nothing arrives

If `sensor.fleet_last_webhook_received` never changes, find which side is at
fault:

1. **Is Home Assistant reachable from the Fleet server?** Run this on the Fleet
   server, with your URL. An empty body is acknowledged and ignored, so it is
   safe, and it should print `200`:

   ```bash
   curl -s -o /dev/null -w '%{http_code}\n' -X POST \
     -H 'Content-Type: application/json' -d '{}' \
     http://192.0.2.10:8123/api/webhook/YOUR_WEBHOOK_ID
   ```

   The sensor should update. If the request fails, use Home Assistant's IP
   address rather than its host name, and check any firewall between the two.
2. **Is Fleet sending?** Only activities created *after* you enable the
   automation are sent, so the "enabled activity automations" entry itself is
   not. Create a new activity, then look for Fleet's connection attempt on the
   Fleet server:

   ```bash
   sudo timeout 90 tcpdump -i any -nn 'tcp port 8123'
   ```

   Fleet logs failed deliveries at error level (`fire activity webhook to`).
   If there are no packets and no error, check whether the Fleet service runs
   behind an HTTP proxy (`systemctl show fleet -p Environment`), which would
   send the request elsewhere.

Polling keeps delivering every activity either way, so a webhook that never
arrives costs speed, not events.

### Security

Fleet does not sign its webhooks, so **the URL is the credential**. It contains
a random 256-bit ID, it is redacted from diagnostics, and by default Home
Assistant accepts it only from your local network. Only turn off **Only accept
webhooks from the local network** if your Fleet server posts from outside it,
and then only over HTTPS.

If the URL leaks, for example into a log, a screenshot or a shared config, tick
**Generate a new webhook URL** in the options and save. The old URL stops
working at once. Open the options again to copy the new one into Fleet's
activity and policy automations.

Integration versions before 0.8.0 fired Fleet's "enabled activity automations"
activity with its details unchanged, so with activity events on, that event
stored the URL in Home Assistant's history. If you enabled Fleet's activity
automation while on one of those versions, generate a new URL.

`fleetdm_policy_hosts_failing` payload:

```yaml
entry_id: 01JABCDEF...
policy_id: 2
policy_name: Windows disks encrypted
critical: true
failing_host_count: 2
# ...the other policy fields, as in the drift events above
hosts:
  - host_id: 7
    host_name: Carol's ThinkPad
    hostname: carol-tp
    url: https://fleet.example.com/hosts/7
host_count: 1
reported_at: "2026-09-25T12:00:00.123456+00:00"
source: webhook
```

---

## Blueprints

Ready-made automations. Each one fills in the trigger and leaves you to choose
what happens, such as a notification to your phone.

| Blueprint | Fires when | |
|---|---|---|
| A policy started failing | A policy goes from passing everywhere to failing somewhere. Optionally critical policies only (Fleet Premium) | [![Import blueprint.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fbreed007%2Fha-fleetdm%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffleetdm%2Fpolicy_failing.yaml) |
| A host went missing | A host stops checking in for longer than your configured window | [![Import blueprint.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fbreed007%2Fha-fleetdm%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffleetdm%2Fhost_missing.yaml) |
| A new host enrolled | Any host enrolls. Within seconds with [webhooks](#webhooks-optional) on | [![Import blueprint.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fbreed007%2Fha-fleetdm%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffleetdm%2Fhost_enrolled.yaml) |
| A host's disk is not encrypted | Any host reports an unencrypted disk. Fleet 4.93+ | [![Import blueprint.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fbreed007%2Fha-fleetdm%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffleetdm%2Funencrypted_disk.yaml) |

Each blueprint's description lists the event data its actions can use. To edit
one by hand instead, the YAML is in
[`blueprints/automation/fleetdm`](blueprints/automation/fleetdm).

---

## Example automations

Written out by hand, for when a blueprint does not fit.

### 1. A critical policy started failing

```yaml
automation:
  - alias: "Fleet: critical policy failing"
    trigger:
      - platform: event
        event_type: fleetdm_policy_failing
    condition:
      # On Fleet Free there is no `critical` flag, so drop this condition.
      - condition: template
        value_template: "{{ trigger.event.data.critical }}"
    action:
      - service: notify.mobile_app_my_phone
        data:
          title: "Fleet: {{ trigger.event.data.policy_name }}"
          message: >-
            {{ trigger.event.data.failing_host_count }} host(s) now failing.
            Fix: {{ trigger.event.data.resolution }}
          data:
            importance: high
      - service: light.turn_on
        target:
          entity_id: light.office_status
        data:
          color_name: red
```

### 2. A specific host has gone missing

Fires once, naming the host, when it has not checked in for longer than your
configured window. Far faster than Fleet's own 30-day `missing` bucket, which is
too slow to notice a laptop that is lost, dead, or has had its agent disabled.

```yaml
automation:
  - alias: "Fleet: host missing"
    trigger:
      - platform: event
        event_type: fleetdm_host_missing
    action:
      - service: notify.mobile_app_my_phone
        data:
          title: "Fleet: {{ trigger.event.data.host_name }} unseen"
          message: >-
            No check-in for {{ trigger.event.data.unseen_hours }}h
            ({{ trigger.event.data.platform }}, last seen
            {{ trigger.event.data.last_seen }}).
          data:
            importance: high
```

### 3. A new device enrolled

Fires once per enrollment, with the host's name and serial. Expected during
provisioning — worth a look otherwise.

```yaml
automation:
  - alias: "Fleet: new enrollment"
    trigger:
      - platform: event
        event_type: fleetdm_host_enrolled
    action:
      - service: notify.mobile_app_my_phone
        data:
          title: "Fleet: new host enrolled"
          message: >-
            {{ trigger.event.data.host_name }}
            (serial {{ trigger.event.data.host_serial }}) just enrolled.
```

### Bonus: everything is fine again

```yaml
automation:
  - alias: "Fleet: policy recovered"
    trigger:
      - platform: event
        event_type: fleetdm_policy_recovered
    action:
      - service: notify.mobile_app_my_phone
        data:
          title: "Fleet: recovered"
          message: "{{ trigger.event.data.policy_name }} is passing again."
```

---

## Free vs Premium

The integration detects your license tier at setup and adapts. **Fleet Free is
fully supported** — no entity errors, no broken sensors.

The one behavioral difference is `binary_sensor.fleet_compliance`:

| Tier | `on` when |
|---|---|
| **Premium** | Any policy flagged **critical** is failing |
| **Free** | Any policy at all is failing |

`critical` is a Fleet Premium field. Rather than reporting permanently healthy on
Free, the sensor falls back to watching every policy. The sensor's `basis`
attribute (`critical_policies` or `all_policies`) tells you which rule is in
effect, and `premium` tells you what was detected.

Per-policy binary sensors behave identically on both tiers.

---

## Diagnostics

**Settings → Devices & Services → Fleet → ⋮ → Download diagnostics**

- **The API token is always redacted**, regardless of settings.
- **Hostnames are redacted by default.** Your Fleet server's URL appears as
  `https://**REDACTED**`. Turn this off in options if you are debugging your own
  setup.
- Policy names and counts are kept even with redaction on — they describe your
  compliance rules, not your machines, and they are what a drift bug report
  actually needs.

### Repair notices

The integration reads at most 2,000 hosts and 2,000 policies, so a
misbehaving server can never keep it paging forever. If your fleet goes past
either limit, a notice appears under **Settings → System → Repairs** saying
so. Everything up to the limit keeps working; anything past it has no entities
and fires no events. The notice clears itself once the list fits again. If you
see it on a genuine fleet, please open an issue so the limit can be raised.

---

## Roadmap

**Phase 1** — config flow with reauth, fleet-level sensors, per-policy
compliance entities, compliance drift events, diagnostics.

**Phase 2** — per-host devices and entities with size gating, vulnerable
software sensor, `host_enrolled` and `host_went_missing` events.

**Since then** — per-label host counts (0.3), disk, MDM and OS-version sensors
(0.4), the platinum quality scale (0.5), webhook push for activities and
failing policies (0.6), disk encryption and blueprints (0.7), Home Assistant
2026.12 compatibility and webhook URL redaction (0.8), Marketplace listing
(0.8.1), and webhook URL rotation (0.9).

**Still open** — team filtering (Fleet Premium only, so it does nothing on
Free).

**Phase 3** — optionally running *pre-existing saved queries* from Home
Assistant. Never arbitrary SQL, and it will require a higher-privilege token
with the trade-off spelled out.

---

## Development

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-test.txt
.venv/bin/python -m pytest tests/ --cov=custom_components.fleetdm
.venv/bin/ruff check custom_components/ tests/
```

Note that Home Assistant 2026.7 and later require Python 3.14. See
[CONTRIBUTING.md](CONTRIBUTING.md) for the full setup, and
[docs/RELEASING.md](docs/RELEASING.md) for the release process.

CI runs pytest against recent Home Assistant releases and the supported floor,
plus strict mypy, ruff, hassfest and HACS validation. The test harness trails
Home Assistant releases, so a weekly canary also boots the newest Home
Assistant from PyPI with the integration (`scripts/canary_smoke.py`) and fails
on any deprecation it reports.

---

## Contributing

Issues and PRs welcome — see [CONTRIBUTING.md](CONTRIBUTING.md). Contributions
are particularly wanted from anyone running Fleet at a scale where per-host
entities become a question rather than an obvious yes. If you have a 200+ host
fleet, opinions on Phase 2's entity gating would genuinely shape the design.

Please note the [read-only boundary](CONTRIBUTING.md#the-read-only-boundary):
this integration does not modify hosts, and PRs that add host-modifying
behavior will not be merged.

## Security

The integration issues `GET` requests only and is designed for a least-privilege
Fleet Observer token. To report a vulnerability, see [SECURITY.md](SECURITY.md)
— please do not open a public issue.

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## License

MIT — see [LICENSE](LICENSE).

Not affiliated with, endorsed by, or sponsored by Fleet Device Management. Fleet
is a trademark of its respective owner; this project uses the name only to
describe what it integrates with.
