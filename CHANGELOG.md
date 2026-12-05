# Changelog

All notable changes to this project are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.9.0] - 2026-12-04

### Added

- **Generate a new webhook URL.** A new option replaces the webhook's ID, which
  is its only credential, and retires the old URL as soon as you save. Use it
  when the URL has leaked. That includes any install that enabled Fleet's
  activity automation while running a version before 0.8.0, which stored the
  URL in Home Assistant's history. The entry reloads once, and the option is
  not saved as a setting.

## [0.8.1] - 2026-12-04

Ready for the Home Assistant Marketplace, which replaced HACS in Home
Assistant 2026.11. No functional changes.

### Added

- **Marketplace categories.** The manifest now declares the category
  `computers_network.monitoring` and the connectivity `network`, which the
  Marketplace uses to filter its catalog. Without them, Fleet appeared under
  no category.

### Changed

- **The README installs from the Marketplace first.** It gives Marketplace
  steps and button for Home Assistant 2026.11 and later, keeps HACS for older
  versions, and explains that a release takes several hours to show up as an
  update. GitHub-only badges and buttons are hidden from the Marketplace's
  copy of the README, which has its own install button.
- Validation runs a November 2026 hassfest, which knows the new manifest
  fields.

## [0.8.0] - 2026-12-04

Ready for Home Assistant 2026.12, plus an early warning for the next upstream
change like it.

### Fixed

- **Deprecation warnings on Home Assistant 2026.12.** 2026.12 logs three
  warnings when the integration sets up, each saying it stops working in
  2027.12. All three come from how the integration built its device
  descriptions, which 2026.11 turned into dataclasses: it read the old
  TypedDict key sets, unpacked the hub's description into the device
  registry, and set the parent link on a description after building it. It now
  asks each Home Assistant version for its fields in that version's terms and
  builds each description in one step. Behavior is unchanged on every
  supported version, back to 2025.2.
- **The webhook URL could end up in Home Assistant's history.** Turning on
  activity automations in Fleet logs an activity whose details include the
  destination URL. That URL is the webhook's only credential, and with activity
  events on, the integration fired it unchanged, so the recorder and logbook
  stored it. Any detail ending in `webhook_url` is now redacted from activity
  events, as it already was from diagnostics.

### Changed

- The options form now says to use Home Assistant's IP address in the webhook
  URL if the Fleet server cannot resolve the host name shown. Home Assistant
  builds that URL from its own network settings, which on Home Assistant OS
  is often `homeassistant:8123`.
- The README has a section on troubleshooting webhook delivery, from setting
  webhooks up against a production Fleet 4.94.

### Added

- **A weekly canary against the newest Home Assistant.** The test suite runs
  on a harness that trails Home Assistant releases and cannot load on newer
  ones, which is how 2026.12's changes went unnoticed. A new scheduled
  workflow installs the latest Home Assistant from PyPI, boots it with the
  integration against a fake Fleet server, checks that the entities and
  devices are created, and fails on any deprecation reported against the
  integration. It found two of the three warnings above that a manual check
  had missed.

## [0.7.1] - 2026-11-12

Keeps the integration clean on Home Assistant 2026.11 and ready for 2026.12.
No functional changes otherwise.

### Fixed

- **Re-authentication and reconfiguring reloaded the integration twice.** Both
  flows asked Home Assistant to reload the entry, and the integration's own
  update listener reloaded it again. Home Assistant 2026.11 logs a deprecation
  warning for this combination ahead of changing it in 2026.12. The flows now
  save the new details and let the listener do the one reload, and still
  reload an entry themselves when its setup had failed, such as on the
  rejected token that started a reauth.

### Changed

- Type-checks cleanly against Home Assistant 2026.11, which turned
  `DeviceInfo` from a TypedDict into a class.

## [0.7.0] - 2026-10-30

The first release since Fleet joined the HACS default store: disk encryption,
ready-made automations, and fixes from a full review of the integration.

### Added

- **Disk encryption.** A per-host `Disk encryption` binary sensor (on means
  FileVault, BitLocker or LUKS is on) and a fleet-wide
  `sensor.fleet_hosts_without_disk_encryption` that names the unencrypted
  hosts and works however large the fleet. Needs Fleet 4.93 or later, which
  added the field to the host list already being read, so it costs no extra
  requests. On older servers the entities are not created, and they appear by
  themselves after a Fleet upgrade.
- **Blueprints** for a policy starting to fail, a host going missing, a new
  host enrolling and an unencrypted disk, each importable with one click from
  the README.

### Fixed

- **The event entity re-fired the previous poll's events after a failed
  poll.** Home Assistant notifies listeners when a refresh fails, while the
  data is still the last successful cycle's, and the entity replayed it. A
  brief Fleet outage could put a policy-failing event on the timeline twice
  and re-trigger automations watching the entity. The bus events automations
  normally use were not affected.
- **The hub device kept showing the old Fleet version after an upgrade** until
  Home Assistant restarted. The version was re-read hourly but never written
  back to the device.
- **Host devices were left behind, empty and undeletable**, when per-host
  entities were switched off or a fleet grew past the 50-host threshold. They
  are now removed with their entities, and can be deleted from the UI.
- A Fleet URL that answers with an HTML page, such as a login page or a proxy
  error, was reported as "Fleet returned HTTP 200". It is now an unexpected
  response, with the hint to check the URL.
- One malformed entry in a Fleet list, such as a host without an ID, took the
  whole list down with an untranslated error. It is now skipped.
- With webhooks on but Fleet never posting to them, every poll rewrote the
  store to keep activities for matching. They are now kept in memory until
  webhooks actually arrive, and capped.

### Changed

- Long list attributes (failing policies, OS versions, vulnerable titles,
  unencrypted hosts) are no longer written to the recorder, so a large fleet
  does not bloat the database or trip its attribute size limit. They are still
  on the entities for display and templates.
- README updated for the HACS default store: no custom repository to add.
- CI tests against Home Assistant 2026.10, 2026.9 and the 2025.2 minimum, and
  type-checks against 2026.10, which moved flow schemas from voluptuous to
  probatio.

## [0.6.0] - 2026-09-25

Fleet can now push to Home Assistant instead of waiting to be polled. It is
opt-in, and nothing changes until you turn it on.

Payload handling follows Fleet's own source at v4.92.1 and has not yet been
checked against deliveries from a live server. If an activity fires twice or a
delivery is not recognized, turn on debug logging for `custom_components.fleetdm`
and open an issue with the logged webhook body.

### Added

- **Webhook push from Fleet**, off by default. Turn it on in the options, and
  the form shows the URL to give Fleet.
  - Fleet's **activities webhook** delivers host enrollments, and opt-in
    activity events, within seconds instead of up to one inventory interval.
  - Fleet's **failing policies webhook** fires the new
    `fleetdm_policy_hosts_failing` event, naming the hosts that started
    failing a policy. Polling only ever sees counts, so this is new
    information rather than faster information.
  - Polling continues alongside, because Fleet does not retry a failed
    delivery. Activities that arrive both ways are matched, including across
    a restart, and fire once.
  - Deliveries are accepted from the local network only by default. The
    webhook ID is redacted from diagnostics.
- `sensor.fleet_last_webhook_received`, a diagnostic timestamp showing whether
  Fleet is reaching Home Assistant at all.
- A `source` key (`poll` or `webhook`) on host enrollment and activity events.

### Changed

- Config entries move to version 1.2, which adds a webhook ID. Existing entries
  are migrated automatically.

## [0.5.0] - 2026-09-25

Meets every rule of Home Assistant's integration quality scale, so the manifest
now declares **platinum**. Also fixes a deprecation that logs a warning per
host device on Home Assistant 2026.9 and would stop working in 2027.8.

### Added

- **A repair notice when a list is cut short.** Hosts and policies are read up
  to a 2,000-item safety limit. Past it, the extra objects silently had no
  entities and fired no events, with only a log line to say so. That now shows
  under Settings → System → Repairs, and clears itself once the list fits.
- **Translated error messages.** Connection, authentication, permission and
  unexpected-response failures from Fleet are raised with translation keys
  instead of English strings built in the API client.
- **Strict type checking** in CI: mypy with the settings Home Assistant core
  applies to its strictly typed integrations.

### Fixed

- **Host devices used a deprecated way to link to the Fleet hub.** On Home
  Assistant 2026.9 this logged a deprecation warning per host device, and it
  stops working in 2027.8. Host devices now link by the hub's registry ID where
  Home Assistant supports it, and the hub device is registered at setup so that
  ID always exists.
- A Fleet response that is valid JSON but not an object is now reported as an
  unexpected response instead of failing later with an `AttributeError`.

### Changed

- The pagination safety cap for hosts and policies now logs at debug level;
  the repair notice replaces the warning that was repeated on every poll.
- CI now tests against Home Assistant 2026.9, replacing 2026.7. The tests use
  the scoped device-registry lookup that 2026.9 requires, falling back to the
  old lookup on 2025.2, which predates it. The integration code itself needed
  no change.
- US English throughout code, comments and docs. User-facing strings,
  entity IDs and event payloads are unchanged.

## [0.4.0] - 2026-08-09

A bug-fix and hardening release, plus five new sensors. Several fixes change
behavior you will notice — those are marked below.

### Added

- Per-host **disk free** as a percentage (enabled) and in gigabytes (disabled),
  plus **osquery version** and **MDM enrollment status** as disabled diagnostics.
  All read from the host list already being fetched, so they cost nothing extra.
- **`sensor.fleet_hosts_on_vulnerable_os`** — how many hosts run an OS version
  with known CVEs, with the full OS spread as an attribute. Fleet aggregates
  this server-side, so it is one request whatever the fleet size.
- Opt-in **`fleetdm_activity`** events covering the rest of Fleet's audit feed.
  The Fleet activity type travels in the payload rather than becoming its own
  Home Assistant event type, so new Fleet activity types work without a release
  here. Off by default: an active Fleet writes a great many of these.
- `quality_scale.yaml` declaring silver, with exemptions recorded and three
  rules honestly marked todo.

### Fixed

- **Premium detection swallowed authentication and connection errors.** It
  caught `FleetError`, which `FleetAuthError` and `FleetConnectionError` both
  subclass, so a rejected token never reached the reauth flow and a brief
  network failure silently pinned the integration to Free-tier compliance
  semantics until the next reload.
- **Hosts deleted from Fleet left orphaned devices** in the registry, and could
  not be removed from the UI either. Devices are now reconciled on every
  inventory refresh, and manual removal is allowed once Fleet has dropped the
  host. *(User-visible: stale host devices will disappear on upgrade.)*
- **Host device details went stale.** Name, model and OS version were captured
  once when the entity was created, so a rename or OS upgrade in Fleet never
  reached Home Assistant without a reload.
- **A host that never checked in could never be reported missing** — the most
  missing a host can be. It now falls back to enrollment time for a grace period.
  *(User-visible: such hosts will start reporting missing.)*
- **Saving the options form disabled per-host auto-gating permanently.** The
  setting is now tri-state (auto/on/off) and round-trips unchanged; the gate is
  also re-evaluated on every refresh instead of only at platform setup.
- The event entity now derives availability from both coordinators, so a
  persistently failing inventory coordinator can no longer stop host events
  while still appearing healthy.
- The activity feed warns when the pagination cap truncates it, matching the
  hosts and policies paths.
- Reauth and reconfigure gained the catch-all error guard the initial setup step
  already had, so unexpected failures show a form error rather than a traceback.
- Server version and license tier are re-read periodically instead of once at
  setup, so a Fleet upgrade or license change is picked up without a reload.

### Changed

- `PARALLEL_UPDATES = 0` on all platforms.
- Entity names embedding a policy or label name use translation placeholders
  instead of f-strings, so the surrounding wording is translatable. Renames
  still follow, which needed care: Home Assistant caches entity names.
- CI actions pinned to commits rather than moving branches.

## [0.3.0] - 2026-08-08

Per-label host counts. Labels are available on Fleet Free, so unlike teams
this works on every tier.

### Added

- **Per-label host count sensors.** One sensor per Fleet label showing how many
  hosts match it, created and removed as labels change. Fleet's built-in labels
  are registered but **disabled by default**: several are always empty on any
  given fleet, and "All Hosts" only restates `sensor.fleet_hosts_total`. Labels
  you created yourself are enabled, since those encode a distinction you chose
  to define. Labels work on Fleet Free.
- A `label_sensors` option to turn the whole set off, which also stops the
  request being made.

### Fixed

- Label membership is read from Fleet's `count` field rather than `host_count`.
  Fleet omits `host_count` entirely for a label with no hosts but always sends
  `count`, so reading the former would have made every empty label report
  nothing at all instead of zero. Verified against a live server, where 7 of 19
  labels were affected.

### Changed

- The three near-identical dynamic-entity helpers for policies, hosts and labels
  now share one implementation, parameterized by how to read IDs from the
  coordinator. Adding a third copy would have been worse than collapsing them.

## [0.2.0] - 2026-08-07

Phase 2. Per-host visibility, vulnerable software, and events for hosts
enrolling or going quiet. No breaking changes: everything from 0.1.x keeps
working unchanged, and the new per-host entities appear automatically on
fleets of 50 hosts or fewer.

### Added

- **Per-host devices and entities.** Each enrolled host becomes its own device
  linked to the Fleet hub, with online and missing binary sensors, a failing
  policy count, and a boot-time sensor (disabled by default). Created
  automatically for fleets of 50 hosts or fewer; above that they are opt-in, so
  a large fleet cannot produce thousands of entities by surprise.
- **`sensor.fleet_vulnerable_software`** — the number of software titles with
  known CVEs, with the most widespread titles as an attribute. Deliberately
  carries no severity: CVSS and EPSS are Fleet Premium fields, and inventing a
  severity from the CVE count would be worse than omitting it.
- **`fleetdm_host_enrolled` and `fleetdm_host_missing` events**, alongside the
  existing policy drift events and on the same event entity. Both follow the
  same rules: nothing fires at setup, one event per transition, and no
  duplicates or losses across a restart.
- Options for the inventory interval, per-host entities, the missing threshold
  and the vulnerable software sensor. Phase 1 deliberately shipped only the
  options it honored; these now control real behavior.
- A second, slower "inventory" coordinator for the host list, vulnerable
  software and activity feed, keeping the expensive calls off the fast cycle.

### Notes

- Fleet's host enrollment activity is `fleet_enrolled`, not the `host_enrolled`
  this project's own spec assumed. Both are accepted so the event works across
  Fleet versions.
- Per-host data comes from the `/hosts` list, which already carries
  `issues.failing_policies_count`. No per-host detail request is made, so a
  large fleet costs one paginated read rather than a request per host.
- Diagnostics now contain host names and IP addresses. Hostname redaction is on
  by default and covers them; software titles are kept, since they describe what
  is installed rather than who runs it.

## [0.1.1] - 2026-08-07

Icon and documentation only. No functional change to the integration.

### Added

- hDPI `icon@2x.png` and `logo@2x.png`, which were missing from the brand folder
  so high-density displays fell back to the smaller images
- Screenshots in the README: the setup dialog, and the device page showing host
  counts beside per-policy compliance sensors

### Changed

- The icon and logo now ship only in `custom_components/fleetdm/brand/`, which
  Home Assistant 2026.3+ reads directly. Home Assistant no longer accepts custom
  integration icons into its brands repository, so the duplicate copy staged for
  that submission has been removed. Users on Home Assistant 2025.2–2026.2 see the
  generic placeholder icon; this is cosmetic and closes as users upgrade.

### Documentation

- Recommend configuring Fleet by hostname rather than IP. A certificate issued
  for the hostname fails verification when connecting by IP, and the tempting
  fix is to disable verification rather than use the name the certificate is for.

## [0.1.0] - 2026-08-07

First release. Fleet-level monitoring and per-policy compliance, read-only.

### Added

- Config flow with connection validation against `/api/latest/fleet/version`,
  URL normalization, and duplicate-server detection
- Reauth flow, triggered automatically when Fleet rejects the stored token
- Reconfigure flow, for planned API token rotation before the old token is
  revoked
- Fleet-level sensors: hosts online, offline, missing, new, total, and failing
  policy count
- `binary_sensor.fleet_compliance` problem sensor, tracking critical policies on
  Fleet Premium and all policies on Fleet Free
- Per-policy problem binary sensors, created and removed dynamically as policies
  change in Fleet, keyed on the stable Fleet policy ID so renames follow
- Per-policy failing-host-count sensors, disabled by default
- Compliance drift events on the bus (`fleetdm_policy_failing`,
  `fleetdm_policy_recovered`) and an `event.fleet_fleet_events` entity
- Diagnostics with unconditional API token redaction and optional hostname
  redaction, on by default
- Options for poll interval and diagnostics redaction

### Notes

- Fleet Free is fully supported. The Premium-only `critical` policy flag is
  detected at setup, and the compliance sensor falls back to watching all
  policies when it is unavailable
- Drift events fire once per transition. Adding the integration to a fleet with
  existing failures does not fire an event storm, and restarting Home Assistant
  neither duplicates nor loses events
- Host counts come from `/host_summary` in a single request per cycle
- Global policies are paginated explicitly, so a large policy library is not
  silently truncated by a server-side page size default
- Fleet renamed its global policies route when it dropped "global" from its
  team terminology. Both spellings are supported: the integration probes
  `/policies` then `/global/policies` and caches whichever the server answers,
  so current and older Fleet releases both work
- Verified against a live Fleet server: 14 hosts, 46 global policies, Free
  tier, with the drift baseline seeding silently rather than firing an event
  for each of the 23 already-failing policies

[Unreleased]: https://github.com/breed007/ha-fleetdm/compare/v0.9.0...HEAD
[0.9.0]: https://github.com/breed007/ha-fleetdm/compare/v0.8.1...v0.9.0
[0.8.1]: https://github.com/breed007/ha-fleetdm/compare/v0.8.0...v0.8.1
[0.8.0]: https://github.com/breed007/ha-fleetdm/compare/v0.7.1...v0.8.0
[0.7.1]: https://github.com/breed007/ha-fleetdm/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/breed007/ha-fleetdm/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/breed007/ha-fleetdm/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/breed007/ha-fleetdm/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/breed007/ha-fleetdm/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/breed007/ha-fleetdm/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/breed007/ha-fleetdm/compare/v0.1.1...v0.2.0
[0.1.1]: https://github.com/breed007/ha-fleetdm/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/breed007/ha-fleetdm/releases/tag/v0.1.0
