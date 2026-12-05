# Releasing

Fleet is listed in the catalog that both the Home Assistant Marketplace
(Home Assistant 2026.11 and later) and HACS (older releases) read:
[hacs/default](https://github.com/hacs/default), where it has been since
2026-10-18 ([hacs/default#9825](https://github.com/hacs/default/pull/9825)).
A published GitHub release is all it takes to ship; nothing is submitted
anywhere per release.

## Cutting a release

1. Bump `version` in [manifest.json](../custom_components/fleetdm/manifest.json).
2. Move the `Unreleased` section in [CHANGELOG.md](../CHANGELOG.md) under the
   new version and update the compare links at the bottom.
3. Open a pull request and wait for CI: `Tests` (each Home Assistant version in
   the matrix), `ruff`, `mypy (strict)`, `hassfest`, `HACS`, and the `Canary`
   run against the newest Home Assistant.
4. Rebase-merge it.
5. Publish the release from `main`, with that version's changelog section as
   the notes:

   ```bash
   awk '/^## \[0.9.0\]/{f=1;next} /^## \[/{f=0} f' CHANGELOG.md > /tmp/notes.md
   gh release create v0.9.0 --title v0.9.0 --notes-file /tmp/notes.md
   ```

A bare tag is not enough; the catalog only picks up published releases.

The `Release` workflow **fails if the tag does not match `version` in
`manifest.json`**. The Marketplace and HACS install the manifest version, not
the tag, so that mismatch is the easiest way to ship a wrong version number.

No build artifact is attached. Both install from the repository source.
`zip_release` was deliberately not used: the HACS validation action cannot
resolve a zip release's contents until one exists, so CI would fail on every
commit before the first release.

## When users see it

The catalog regenerates about every 4 hours and Home Assistant reads it about
every 6, so a release can take up to about 10 hours to show up as an update.
To check sooner, look for the new version in the catalog data:

```bash
curl -s https://data-v2.hacs.xyz/integration/data.json \
  | python3 -c 'import json,sys; d=json.load(sys.stdin); print([v["last_version"] for v in d.values() if v.get("domain")=="fleetdm"])'
```

## Marketplace metadata

The Marketplace reads a few things HACS ignored:

- `categories` and `connectivity` in `manifest.json` place the integration in
  its browse view and filters.
- Anything in the README between `<!-- ha-marketplace:exclude-start -->` and
  `<!-- ha-marketplace:exclude-end -->` is left out of its listing page. The
  badges sit inside those markers.
- The icon comes from `custom_components/fleetdm/brand/` through Home
  Assistant's brands proxy. See [BRAND_ASSETS.md](BRAND_ASSETS.md).

## Brand icon: nothing to submit

Home Assistant **no longer accepts custom integration icons** into the
home-assistant/brands repository. Since 2026.3, integrations ship their own from
`custom_components/fleetdm/brand/`, which this one does.
[brands#10930](https://github.com/home-assistant/brands/pull/10930) passed every
CI check and was still closed as out of policy. Don't re-submit.

## How it got into the catalog

Kept as a record. The requirements from
[hacs.xyz](https://hacs.xyz/docs/publish/include/) were: a public GitHub
repository with a description, topics, and issues enabled; at least one
published release; passing HACS and hassfest actions with no ignores; a
`hacs.json` with a `name`; a valid `manifest.json`; exactly one integration
under `custom_components/`; and an icon.

The submission was a pull request to hacs/default adding `breed007/ha-fleetdm`
to the `integration` file in alphabetical order, from a branch off `master`,
opened from a personal account so maintainers could edit it.
