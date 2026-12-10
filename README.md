# Beetlewood Farms North Atlas

### → <https://beetlewood.gfmcloud.com/>

Fallback: <https://gfmcloud.github.io/beetlewood-north-atlas/>

Interactive atlas over Roy Morris's (`roymorrisii`) iNaturalist records, scoped to his 6 acre
farm in Griffin, GA (Lamar County). Six tabs: an Overview, County Records (what the farm
has added to Lamar County's records), a taxonomic Tree of Life, a seasonal phenology
calendar, a data derived "what he logs" interest profile, and a gap checklist of nearby
species he has not recorded yet, ranked by that interest profile. Beside it sits **Blacklight
Night** (`blacklight/index.html`), a small game over the same records: pick a night of the
year and log the insects Roy recorded on the farm around that date.

**`BUILD_SPEC.md` is the source of truth** for decisions, formulas, data model and hosting.
Read it before changing anything.

## Status

**Live.** On Cloudflare Pages at `beetlewood.gfmcloud.com` since 2026-08-13, with GitHub
Pages (live since 2026-07-31) kept as a fallback. Both serve `master`, which
`.github/workflows/refresh.yml` refreshes every Sunday. Roy only ever opens the URL above -
he never runs anything.

- `index.html` - **the atlas.** Six tabs, self contained, ~1.4 MB, opens by double click.
  Generated - edit `scripts/templates/tpl_atlas.html`, never this.
- `blacklight/index.html` - **Blacklight Night**, the game. Self contained, ~390 KB, fonts
  inlined. Generated - edit `scripts/templates/tpl_blacklight.html`, never this. Live since
  2026-11-16, linked from the atlas header. Its use of `localStorage` for the notebook is a
  rule exception with no recorded decision from Graham yet. BUILD_SPEC §17.
- `scripts/` - the pipeline, steps 0 to 6, working. Step 6 builds the game. Offline steps run
  in under a second.
- `explore/explorer-2pane.html`, `explore/sunburst-zoom.html` - the two taxonomy views as
  standalone pages. The atlas ports both into its Tree of Life tab; these are still generated
  because a single view is sometimes the thing you want.
- `wireframe/index.html` - the original 4 tab prototype with a mocked gap list. **Superseded**,
  kept for reference only.
- `archive/explorations.html` - radial tree + co-occurrence brain map. Not in the product,
  kept because the co-occurrence lens is the strongest candidate for a future tab.

The weekly job re-pulls from the iNaturalist API, rebuilds, **verifies the page renders in a
real browser, and only then commits** - a failed run leaves the site on the last good data.
BUILD_SPEC §13 lists four GitHub settings the refresh depends on. Three fail **silently** if
wrong; one of them (Actions permissions) defaulted to read-only and had to be changed. The
fourth: `master` is protected by a ruleset that requires pull requests, so the refresh pushes
with a write deploy key (secret `REFRESH_DEPLOY_KEY`) that the ruleset lets through. §12
records the rest.

## Layout

```
AGENTS.md      rules for agents working in this repo
CLAUDE.md      auto-loaded by Claude Code; imports AGENTS.md
BUILD_SPEC.md  decisions, data model, formulas, hosting, caveats - START HERE
KICKOFF.md     the original build prompt - all done, kept as history
README.md      this file
index.html     THE PRODUCT - the assembled atlas (generated)
scripts/       the pipeline + templates + vendored D3 (scripts/README.md)
data/          farm_data, taxonomy, interest, tree_data, gap_pool, county, taxa_cache
explore/       generated single-view taxonomy pages
blacklight/    generated Blacklight Night game page (BUILD_SPEC §17)
shots/         screenshot.py output - gitignored
wireframe/     superseded 4 tab prototype
archive/       superseded prototypes
_to_delete/    the dropped icicle view, awaiting removal
.github/       refresh.yml (weekly), checks.yml and guard.yml (pull request checks)
```

## Running it

Nothing here needs a server, and Roy never runs any of it - all builds happen in CI and he
only ever opens a URL.

```bash
python3 scripts/fetch_observations.py --check   # validate the API, 2 requests
python3 scripts/fetch_observations.py           # step 0  (network)
python3 scripts/fetch_taxonomy.py               # step 1  (network)
python3 scripts/build_interest.py               # step 2  (offline)
python3 scripts/build_tree.py                   # step 3  (offline)
python3 scripts/fetch_gap_pool.py               # step 4  (network)
python3 scripts/fetch_county.py                 # step 4b (network)
python3 scripts/build_pages.py                  # step 5  (offline)
python3 scripts/build_blacklight.py             # step 6  (offline) - blacklight/index.html
```

The iNat API is public read and needs no credentials. It is reachable from a normal machine
but is often blocked from sandboxed environments - a fetch failure there is the environment,
not the code.

## Key facts

- Observer: `roymorrisii` (user_id 532376; 764712 is a CSV export job, not him),
  entomologist, Cerambycidae specialist.
- Farm: 376 Lamar County Line Rd, Griffin, GA, in **Lamar County** (not Spalding) -
  lat 33.18, lng -84.20, **2 km scope**.
  Every farm record sits within 0.64 km of centre; the next cluster is ~10 km out.
- Nearby scope, for the gap pool only: 15 km, which held 2,181 research-grade species at 2026-12-10.
- Farm subset (2026-12-10 refresh, grows on every run): 3,284 observations, 1,551 species,
  2,937 taxa, 2023-2026, 79% research grade. **Every count here is a dated snapshot** - Roy
  logs actively. The invariant is that the totals reconcile, which `build_tree.py` asserts.
- Gap checklist at the 2026-07-31 refresh: 838 species he has never recorded anywhere, 1,053 not yet
  recorded on the farm.
- Full account (not the farm): ~8,300 observations at 2026-07-31, several countries. His
  life list read 4,276 from `species_counts` and 4,381 once farm records are folded in -
  both correct, see BUILD_SPEC §11 (4,872 folded in at 2026-12-10).
- iNat API v1, base `https://api.inaturalist.org/v1`, no auth, CORS open, ~60 req/min.
- **This repo is public and must stay free of the iNat CSV export.** An own-account export
  carries true coordinates for obscured records - 87 of his, 5 on the farm, including a
  yellow fringed orchid and an eastern box turtle. `.gitignore` blocks `*.csv`; the export
  lives outside the repo. The built site exposes only the farm centre. BUILD_SPEC §11.
