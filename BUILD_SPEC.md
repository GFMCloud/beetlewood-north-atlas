# Beetlewood Farms North Atlas - Build Spec

**Single source of truth.** Decisions, data model, formulas, hosting, caveats. Reconciled
2026-07-31, when `HANDOFF.md` was folded in here and archived because the two files had
drifted into contradicting each other on every locked decision. Brought current with the
repo and its GitHub settings on 2026-12-10.

---

## 1. The project

An interactive atlas over one iNaturalist observer's records, scoped to a single property.
Roy F Morris II (`roymorrisii`, user_id 532376) is an entomologist specialising in longhorn
beetles; the property is his ~6 acre farm "Beetlewood Farms North", 376 Lamar County Line Rd,
Griffin, GA (lat 33.18, lng -84.20), in **Lamar County**. Roy is Graham's dad.

Two identifiers in earlier drafts of this document were wrong, both in ways that fail
silently rather than loudly, and both are fixed above:

- **user_id was 764712**, which is the id of his CSV *export job* (`observations764712.csv`),
  not of him. `species_counts?user_id=764712` returns 0 results rather than an error.
  Nothing read it, because every fetcher passes `user_login`.
- **The county is Lamar, not Spalding.** The postal address is "Lamar County Line Rd" and
  the town is Griffin, which *is* in Spalding - so the plausible guess is the wrong side of
  the line. Confirmed against `place_ids` on 600 farm records: 600 of 600 in Lamar.
  `tpl_atlas.html` shipped a disabled "Spalding County, GA" option on that bad reasoning.

**Two scopes, and they are not the same number.** The farm itself is a 2 km radius
(`FARM_RADIUS_KM`); "what other people record nearby", used only for the gap pool, is 15 km
(`NEARBY_RADIUS_KM`). Both live in `scripts/inat.py`. Conflating them inflates every headline
figure on the site by 25% - see §11.

Farm subset as of the **2026-12-10** refresh: **3,284 observations, 1,551 species, 2,937
taxa in the tree, 2023-2026, 79% research grade**, heavily skewed to insects (Insecta 2,823
obs; then Plantae 221, Aves 112, Arachnida 58, a long tail). At the first committed refresh,
2026-07-31, it read 1,405 observations, 955 species and 1,939 taxa; most other counts in this
document date from then. **These figures move on every refresh.** Treat every count in this document as a dated snapshot, not an invariant. The
invariant is that the totals reconcile, which `build_tree.py` asserts. His full account is
8,287 observations across several countries - **do not treat the account as the farm.**

## 2. Locked decisions

- **Audience: a tool Roy actually uses.** Utility and currency over gift polish. The gap
  checklist is a first class feature.
- **Roy is non technical and Windows only.** Anything he operates is a browser URL. Never a
  shell, script or Python run. All builds run in CI.
- **Data strategy: hybrid.** Pre baked JSON committed to the repo for instant offline safe
  load, plus a weekly automated refresh. Nothing is fetched on page load.
- **Tree of Life is one tab with an Explorer <-> Sunburst toggle.** Not two tabs.
- **Hosting: Cloudflare Pages at `beetlewood.gfmcloud.com`, with GitHub Pages as a live
  fallback**, both serving the committed files on `master` and refreshed by a weekly GitHub
  Actions cron. Repo `GFMCloud/beetlewood-north-atlas`, public. Cloudflare Pages (since
  2026-08-13) is connected to the repo with **no build command and the root as output
  directory**; a `beetlewood` CNAME in the `gfmcloud.com` zone on AWS Route 53 points at it.
  The site stays public and indexable: no `noindex`, no `robots.txt` block. GitHub Pages
  (`gfmcloud.github.io/beetlewood-north-atlas/`) stays on in "deploy from a branch" mode,
  which is not a detail: a push made with the default `GITHUB_TOKEN` does **not** trigger
  other workflows, so an Actions based Pages deploy would never fire and the site would
  silently stop updating. Retiring the fallback is a separate decision.
- **Interest is one formula at three ranks** (§6). The old genus level
  `log1p(obs)+log1p(species)` metric is gone.
- **Observations are refetched from the API every run** (§5 step 0). This is what makes the
  weekly refresh real.
- **Farm scope is a 2 km radius, verified against the export** (§11). The 15 km figure that
  appeared in earlier drafts was the nearby-species radius, not the farm.
- **Dropped:** the icicle view (out of the product; its two files wait in `_to_delete/`), the radial tree and force directed brain map
  (`archive/explorations.html`, kept for reference only), the old sunburst tab in the
  wireframe. No in browser "Refresh now" button in v1.

## 3. State of the build

1. **Atlas shell - DONE** (2026-07-31, sixth tab added 2026-08-11). One self contained SPA
   at `index.html`, generated from `scripts/templates/tpl_atlas.html` through
   `build_pages.py`. Tabs:
   - **Overview** - stat tiles + species accumulation curve, now carrying the Chao2
     richness estimate as a reference band (§16).
   - **County Records** - what the property has contributed to Lamar County's fauna (§16).
   - **Tree of Life** - one tab, Explorer <-> Sunburst toggle, Explorer the default. Both
     `explore/` views ported rather than rebuilt; §8 records how.
   - **Seasonal Calendar** - phenology heatmap + stacked monthly bars.
   - **What He Logs** - the interest profile from `data/interest.json` (§6), at all three
     ranks rather than only classes.
   - **Gap Checklist** - real data (§7).

   The accumulation curve lives on Overview only. §3 originally listed it under Overview
   *and* Seasonal; rendering the identical chart twice was worse than picking one, so
   Seasonal got stacked monthly bars instead.

2. **Gap checklist - DONE.** `fetch_gap_pool.py` has now run in full. Numbers and the
   `COUNT_EXP` decision are in §7.

3. **Refresh automation - DONE and proven on a runner** (2026-07-31).
   `.github/workflows/refresh.yml`. Weekly cron Sundays 06:12 UTC plus `workflow_dispatch`.
   Runs the pipeline steps, then verifies in a real browser, and only commits if that
   passes - a failed run leaves the site on the last good data. Three dispatches were
   watched end to end: green in ~2m10s, all five steps plus verification, and a no-change
   run correctly printing "Nothing changed - not committing". §12 records what the live
   runs found. Step 4b (added 2026-08-11) adds ~60 requests and roughly three minutes,
   mostly paging Georgia; it has run on the runner in every weekly refresh since.

   Since 2026-12-10 the commit is pushed with a write **deploy key**, not the default
   `GITHUB_TOKEN`, because a branch ruleset on `master` now requires pull requests. The
   2026-12-06 run was rejected at the push for exactly that reason. §13 has the setup.

4. **Deploy - DONE.** Live at **<https://beetlewood.gfmcloud.com/>** on Cloudflare Pages
   since 2026-08-13, with **<https://gfmcloud.github.io/beetlewood-north-atlas/>** (GitHub
   Pages, live since 2026-07-31) kept as a fallback. §2 has the hosting setup.

   At the first GitHub Pages deploy, 2026-07-31: HTTP 200, 1,015,497 bytes (exactly
   `index.html`), all five tabs render, 1,939 sunburst paths, 50 gap rows, zero console
   errors.

5. **Blacklight Night - DEPLOYED** (on `master` since 2026-11-16). A second page beside
   the atlas at `blacklight/index.html`: a game over the same records, linked from the atlas
   header. Built by step 6 and refreshed by the same weekly job. §17 has the design. Two of
   its choices still have no recorded decision from Graham: the `localStorage` exception in
   §17.2 and the vendored fonts in §17.3.

**The output is `index.html`, not `atlas.html`.** Pages in deploy-from-a-branch mode serves
the repo root, so the file has to be `index.html` for Roy to get a bare URL rather than one
with a path on the end. Earlier drafts of this spec called it `atlas.html` throughout.

## 4. Repo layout

```
AGENTS.md          rules for agents working in this repo
CLAUDE.md          auto-loaded by Claude Code; imports AGENTS.md
README.md          human orientation
BUILD_SPEC.md      this file - the source of truth
KICKOFF.md         the original build prompt - every step is done, kept as history
handoff-beetlewood-cloudflare-migration-2026-08-13.md
                   record of the Cloudflare move - complete, kept as history
index.html         THE PRODUCT - the assembled atlas  (GENERATED, ~1.4 MB)
.github/workflows/
  refresh.yml      weekly cron - runs every pipeline step, verifies, then commits
  checks.yml       required check on pull requests (agent-permissions)
  guard.yml        required check; fails any PR that changes .github/ (agent-permissions)
scripts/           the pipeline (see scripts/README.md)
  inat.py                shared API helpers + the farm scope constants
  fetch_observations.py  step 0  (network)
  fetch_taxonomy.py      step 1  (network)
  build_interest.py      step 2  (offline)
  build_tree.py          step 3  (offline)
  fetch_gap_pool.py      step 4  (network)
  fetch_county.py        step 4b (network) - county + statewide context, §16
  build_pages.py         step 5  (offline) - also composes the atlas payload
  build_blacklight.py    step 6  (offline) - the Blacklight Night page, §17
  screenshot.py          verification helper, NOT a pipeline step
  templates/         tpl_explorer.html, tpl_sunburst.html, tpl_atlas.html,
                     tpl_blacklight.html
  vendor/            d3.v7.min.js (v7.9.0)
                     fonts/ - six woff2 files + their OFL licences, §17.3
data/              farm_data.json, taxonomy.json, interest.json, tree_data.json,
                   gap_pool.json, county.json, taxa_cache.json
                   NO CSV HERE - the export carries obscured-species coordinates and is
                   gitignored and kept outside the repo. See §11.
explore/           explorer-2pane.html, sunburst-zoom.html  (GENERATED)
                   still shipped as standalone single-view pages
blacklight/        index.html - the Blacklight Night game  (GENERATED, ~390 KB), §17
shots/             screenshot.py output - gitignored, not part of the product
wireframe/         index.html - prototype, superseded by the assembled app
archive/           explorations.html - radial tree + brain map, not in the product
_to_delete/        icicle.html, tpl_icicle.html - the dropped icicle view, awaiting removal
```

## 5. The pipeline

| step | script | in -> out | network |
|---|---|---|---|
| 0 | `fetch_observations.py` | iNat API -> `data/farm_data.json` | yes |
| 1 | `fetch_taxonomy.py` | farm_data -> `data/taxonomy.json` (ancestry) | yes |
| 2 | `build_interest.py` | farm + taxonomy -> `data/interest.json` | no |
| 3 | `build_tree.py` | farm + taxonomy -> `data/tree_data.json` | no |
| 4 | `fetch_gap_pool.py` | iNat API -> `data/gap_pool.json` | yes |
| 4b | `fetch_county.py` | iNat API -> `data/county.json` | yes |
| 5 | `build_pages.py` | all five JSONs + D3 -> `explore/*.html` **and `index.html`** | no |
| 6 | `build_blacklight.py` | farm_data + taxonomy + tree_data (to reconcile) + vendored fonts -> `blacklight/index.html` | no |

Run in that order. Conventions the pipeline enforces and you must keep:

- 30 id batches, ~1.1 s pace, retries. All of it lives in `scripts/inat.py`; use it rather
  than writing new HTTP code.
- **The farm scope constants live in `inat.py` and nowhere else.** Do not re-hardcode
  lat/lng/radius/user in a script or a template.
- `fetch_observations.py` refuses to write an empty file and refuses a >10% drop in
  observation count without `--allow-shrink`. That guard is the difference between a cron
  that fails loudly and one that quietly publishes an empty atlas.
- `build_tree.py` asserts every parent equals the sum of its children and that the root
  equals `meta.total_obs`.
- `build_pages.py` asserts no external `<script src>`, no web storage, and no unfilled
  placeholder survive inlining, **before** writing the file.
- `build_blacklight.py` asserts, **before** writing: the records in its payload equal the
  insect and arachnid observations in `farm_data.json` and the same count in
  `tree_data.json`, every date is a real day, the payload carries only the fields §17.1
  lists, and the page's code names no coordinate, loads no external script, stylesheet,
  font or image, links nowhere but the atlas and iNaturalist observations, and uses no web
  storage beyond the one key §17.2 allows. The page-code checks are a deny list, not a
  proof - §17.1. It does **not** relax the `build_pages.py` assertion; the atlas pages still ship
  with no web storage at all.
- Templates carry `/*__DATA__*/`, `/*__TREE__*/`, `/*__ATLAS__*/` and `/*__D3__*/`
  placeholders; each template uses whichever it needs. `tpl_blacklight.html` carries its own
  three: `/*__BLACKLIGHT__*/`, `/*__FONTS__*/` and `/*__NOTEBOOK_STORE__*/`. Edit templates,
  never the generated HTML.
- **Step 5 composes the atlas payload, it does not dump the JSONs.** `farm_data.json` is
  550 KB and the atlas needs four fields of it; the gap subtraction needs 4,381 life-list
  ids the browser would only use to compute one boolean per pool row. Both fold offline in
  `build_pages.py`, so the page ships aggregates - accumulation points, a class x month
  grid, and gap rows that already carry their weight and their two seen-flags. That, plus
  both tree views reading one shared `#treeData` block, is why `index.html` was ~990 KB at
  1,405 observations rather than the ~1.5 MB §8 predicted. It grows with the records: ~1.4 MB
  at 3,284 observations (2026-12-10).
- `python3 scripts/build_pages.py --gap-top 30` prints the ranked gap list and writes
  nothing. Use it to re-check the ranking after any change to §6 or §7.
- `fetch_observations.py`, `fetch_gap_pool.py` and `fetch_county.py` take `--check`
  (`fetch_taxonomy.py` does not): one tiny request that prints the response shape.
  Use it before committing to a full pull.

## 6. Interest scoring - one formula, three ranks

Computed by `build_interest.py` into `data/interest.json`.

```
effort      = observation count
depth       = distinct species
recency     = fraction of observations in the last 365 days, anchored to --asof
persistence = distinct months of the year present

normalise each 0..1 across peers in the same grouping (effort and depth on log1p), then
interest = 100 * (0.35*effort + 0.30*depth + 0.20*recency + 0.15*persistence)
```

Applied three times: classes ranked against classes, families against families, genera
against genera. **A score is only comparable within its own grouping.** That is not a
technicality - ignoring it is what produced the ranking bug described in §7.

Two things that must not regress:

- **Recency is anchored to the run date** (`--asof`, default today). A frozen anchor stops
  decaying the moment the cron starts running, and nothing would surface the drift.
- **There is one definition of "interest".** Earlier snapshots shipped a second, undocumented
  one at genus level (`log1p(obs)+log1p(species)`, scale 1.4-5.0) alongside the 0-100 class
  score. Both were called "interest" and they were not comparable. `class_interest` and
  `genus_interest` have been removed from `farm_data.json`; `interest.json` is the only
  source. Verified: the class scores this formula produces reproduce the old shipped values
  exactly, so nothing visible changed at class level.

`interest.json` shape:

```
asof, recent_days, weights{}, mult_span_lo
class{}   family{}   genus{}      each: {obs, species, recent_frac, months, years, interest}
family_class{}       family -> the iconic class its records sit under
family_multiplier{}  family -> the gap weight multiplier (§7)
coverage{}           observations, without_family, without_genus
```

## 7. Gap checklist

```
pool  = gap_pool.json
seen  = (life_taxa, life_names)  |  (farm_taxa, farm_names)   -- user toggle
gaps  = pool where tid NOT in seen_ids AND name NOT in seen_names

weight(g) = interest.class[g.iconic] * family_multiplier[g.family]   (default 1.0)
rank(g)   = weight(g) * log1p(g.count) ** COUNT_EXP
```

**Match on id AND name.** Matching ids alone produced 2 false gaps out of 840 on the first
real run, both worth understanding because they are structural, not flukes. `Xanthotype` is a
genus he has recorded; `species_counts` rolls up to the finest rank available, so it can be
absent from his own rollup while present in the pool - the fix is unioning `farm_taxa` into
`life_taxa`. `Hericium erinaceus` carries id 1520823 in his records and 49158 in the pool,
because iNat splits and merges taxa and an observation keeps the id it was made under - the
fix is matching scientific name as a second key. Earlier drafts of this spec claimed both
sides were species-rank rollups and therefore directly comparable. That was wrong.

**Why a multiplier and not `family_interest ?? class_interest`.** The obvious rule is wrong,
and wrong in the worst direction. Family scores are normalised among families and class
scores among classes, so the two scales never meet: measured on the real data, Insecta scores
94.0 while the single best represented family tops out at 91.0. Under the `??` rule **all 133
of his insect families ranked below the baseline of a family he has never touched** -
Cerambycidae, his own speciality, landed at 63.9 against a 94.0 baseline. The gap list would
have systematically demoted exactly what it exists to surface.

The multiplier form fixes it. `family_multiplier` is `MULT_SPAN_LO + percentile of the family
within its own class`, with **`MULT_SPAN_LO` pinned at 1.0**. An unlogged family has no
multiplier and sits at the class baseline; a logged family can only score at or above it.
The floor matters: 112 of his 248 families have exactly one record (Buprestidae among them),
and any floor below 1.0 means logging a family once penalises it relative to never having
touched it. Measured after the fix: 133/133 logged insect families at or above baseline,
Cerambycidae 11th of 133 at weight 180.9 against a 94.0 baseline, Buprestidae at 94.8.

**`COUNT_EXP` = 0.5, SHIPPED.** Calibrated against the real pool, re-measured 2026-07-31
after the full pull. The nearby counts are tiny: across the 838 lifer gaps the median is
**1** and the maximum is **26**. The worked example in earlier drafts assumed a weed with 180
nearby records dominating a longhorn with 12. No such species exists here. `log1p` over a
1-26 range spans 0.69 to 3.30, about 4.8x, against a weight range of roughly 47-185, about
4x - so the two terms are already comparable and the "abundance drowns interest" worry does
not materialise on this data.

What the exponent actually controls is how insect-heavy the top of the list is. Measured on
the 838 lifer gaps:

| COUNT_EXP | insects in top 50 | beetles in top 50 |
|---|---|---|
| 1.00 | 32 | 8 |
| **0.50** | **38** | **7** |
| 0.25 | 48 | 7 |

**Ship 0.5.** At 0.25 the list is 48/50 insects, which loses the genuinely useful "you have
somehow never logged this common thing" signal; at 1.0 it drifts plant-heavy. Note the beetle
count barely moves either way - there simply are not many nearby research-grade beetle records
he has missed, because he is the local authority. Getting to beetles is the group filter's
job, not the sort's. The UI says so rather than implying the global ranking does it.

**Which population you calibrate on matters.** The table above is the *lifer* list. The
not-yet-on-farm list is a different and larger population (1,053 rows) and runs hotter -
46/50 insects at the same exponent - because it also contains everything he has recorded
elsewhere but not here. Comparing a mix measured on one against a figure measured on the
other will look like a regression and is not one.

The raw lifer gap mix is Plantae 343, Insecta 258, Fungi 131, Arachnida 44, and a long tail -
so the interest weighting is doing real work to surface insects from a plant-majority pool.

**An iconic group with no interest score falls back to the weakest logged class, not to
zero.** 9 pool species sit in groups he has never logged (Actinopterygii 8, Unknown 1). A
zero weight would delete them from a list whose entire purpose is showing what he is missing;
the weakest class he *has* logged (Mollusca, 20.0) sorts them to the bottom but keeps them
visible.

Numbers at the 2026-07-31 pull, dated like every other count here: pool **1,807**, of which
**838** are true lifers and **1,053** are not yet recorded on the farm. 480 distinct families
appear in the pool and 231 of them carry a multiplier - the other 249 sit at the class
baseline of 1.0.

UI as built: scope (radius; the county option is present but disabled - it was mislabelled
"Spalding County" until 2026-08-11 and the place lookup it was waiting on now exists as
§16's `county.json`, whose `pool` holds the 861 taxa others have recorded in Lamar and he
has not. What still blocks it is that the pool carries no family or order names, which both
the weighting above and the group filter require), not-yet-logged (anywhere -> subtract
`life_taxa` ∪ `farm_taxa` | on farm -> subtract `farm_taxa`), group filter (iconic group or
order, both with counts, from the baked pool), min nearby count, and a free-text filter over
name/common/family/order. Each row shows the weight that drove its rank; the hover shows the
full `weight × log1p(count)^COUNT_EXP` arithmetic. Rows are paged 50 at a time.

Both the subtraction and the weight are computed in `build_pages.py`, not in the browser -
each row ships with its weight and two booleans (`lg` = not logged anywhere, and implicitly
not on the farm, since rows already on the farm are dropped at build time).

## 8. Tree of Life - merging the two views

Both templates are complete standalone documents. Two things were checked directly rather
than assumed:

- **JS scope is already safe.** Both main scripts are wrapped in
  `(function(){ "use strict"; ... })()`. Concatenating them does not throw. (An earlier
  review claimed a redeclaration `SyntaxError` here - that was a false positive from reading
  declarations inside the existing IIFE.)
- **DOM ids were not safe.** `treeData`, `theme` and `hsub` were duplicated across the two
  templates, so a merged page silently cross wired: both scripts read whichever `#treeData`
  came first, both dark mode toggles bound to the same button. Ids are now prefixed `ex-` and
  `sb-`. A merged smoke page renders both views simultaneously - 11 class rows and 1,930
  sunburst paths, zero JS errors, zero duplicate ids.

**Assembly is done** (2026-07-31), and what it took was more than prefixing ids.

- **Id prefixes alone were not enough.** The two templates still shared *class* names with
  each other and with the new shell - `.card`, `.stat`, `.stats`, `.crumb`, `.note`, `.btn`,
  `.nm`, `.sep`, `.swatch`, `.legend`, `.seg` all collided. The explorer's `.card` is a
  species thumbnail; the shell's `.card` is a padded panel. Merged flat, every thumbnail
  would have picked up panel padding. So the port namespaces **everything**: `x-*` classes
  and `ex-*` ids for the explorer, `s-*` classes and `sb-*` ids for the sunburst, with all
  view CSS scoped under `.exv` / `.sbv`. Keep new names inside those namespaces.
- **One shared tooltip.** Both views and all four charts draw into a single `#tip`; the
  innards are `.tip-t` / `.tip-r` / `.tip-v`.
- **One copy of the tree.** Both views read the same `#treeData` block instead of `ex-` and
  `sb-` copies, which is 350 KB saved.
- **Default view is the Explorer.** It is searchable and reads as a tool; the sunburst is the
  picture. Roy is the audience (§2), so the tool goes first.
- **Theme.** One toggle in the shell chrome, with a hook list. Only two things need repainting
  on a flip: the sunburst resolves its fills to hex at draw time, and the heatmap picks its
  cell-label ink by contrast (§9). Everything else is CSS custom properties and follows on
  its own.

Verified on the built page: **48 ids, no duplicates**; `screenshot.py --tabs` reports 1,947
marks and zero console errors across all seven views.

The 20 shared CSS custom properties had identical values in both templates and merged cleanly.
Size at assembly was **~990 KB** (~1.4 MB by 2026-12-10, as the records grew), not the
~1.5 MB estimated here, because step 5 composes the payload rather than dumping the source
JSONs (§5) and the tree is inlined once.

## 9. Design conventions

- **Self contained, single file, offline safe.** Everything inline. No CDN, no web storage.
  `build_pages.py` enforces it. **Honest exception:** taxon photos are remote iNat S3 URLs.
  Opened with no network the pages render fine and photo cards show a "photo offline"
  placeholder. Keep that fallback; do not claim the pages are fully offline without it.
- **No web storage means the dark mode toggle cannot persist** across loads. That is a
  deliberate trade, not an oversight. Roy will re-toggle each visit.
- **One exception to "no web storage" is PROPOSED and PENDING Graham's OK:** the Blacklight
  Night page keeps the visitor's notebook in `localStorage`. It applies to
  `blacklight/index.html` only and is not settled until Graham says so - §17.2. "No CDN"
  has no exception: that page's fonts are vendored and inlined - §17.3.
- **Validated palette**, class -> colour fixed. Reference `--c-<Class>` custom properties,
  never raw hex.

  | | Insecta | Plantae | Aves | Fungi | Arachnida | Reptilia | Amphibia | Mammalia | other |
  |---|---|---|---|---|---|---|---|---|---|
  | light | #2a78d6 | #eb6834 | #1baf7a | #eda100 | #e87ba4 | #008300 | #4a3aa7 | #e34948 | #b7b4aa |
  | dark  | #3987e5 | #d95926 | #199e70 | #c98500 | #d55181 | #008300 | #9085e9 | #e66767 | #6f6d64 |

  The palette covers 9 buckets; his data has 11 iconic groups. Animalia, Protozoa and
  Mollusca (5 observations between them) collapse to "other". `wireframe/index.html` used
  raw hex rather than the tokens and was missing `#6f6d64` entirely; **that conversion is
  done** - `index.html` carries 21 `--c-<Class>` references and no palette colour hard coded
  anywhere. The only hex literals left in `tpl_atlas.html` outside the two token blocks are
  `#ffffff` and `#14140f`, which are label ink, not palette. Check it with:

      grep -o '#[0-9a-f]\{6\}' scripts/templates/tpl_atlas.html | sort -u

- Colour follows the class, never the rank. A filter must not repaint survivors.
- **Text on a filled mark picks its ink by measured contrast, not by a threshold.** The
  seasonal heatmap shades each cell with its group's own hue at varying opacity. A fixed
  "opacity >= 0.5 means white text" rule reads fine on the blue and green ramps and washes
  out on Fungi's `#eda100`. `inkOn()` blends the fill over `--panel` for real, computes
  relative luminance, and returns whichever of white / `#14140f` actually has more contrast.
  It is theme independent by construction, which is why the heatmap redraws on a theme flip.
- Hover tooltips on marks, zoom/pan on big canvases, selective direct labels. The palette,
  the class mapping and the interaction rules above are the whole convention - follow them
  directly. (If a `dataviz` skill happens to be available it is worth reading, but nothing in
  this repo provides one, so do not go looking for it.)

## 10. Data model

**`data/farm_data.json`** - `meta`, `observations[]` with `d m y cls g sci com tid q img url`,
`life_taxa[]`, `farm_taxa[]`. Interest blocks deliberately absent (§6).

**`data/taxonomy.json`** - `{"<taxon_id>": {rank, name, common, chain}}`, chain maps each
major rank to `[name, taxon_id]`. 952 taxa, 951 with order, 947 with family.

**`data/tree_data.json`** - `{meta, tree}`. Nested node:

```
n  name              o  observation count        k  children (absent on leaves)
r  rank              s  distinct leaves beneath   id iNat taxon_id (for deep links)
c  iconic class      d  total descendant taxa
leaves add:  cm common name - im photo url - u sample obs url - q research grade count
             mo months present [1..12] - f/l first & last obs date
```

Ranks present: `root, class, order, family, genus, species`, plus `stub` and `unresolved`.

**`data/gap_pool.json`** - `{meta, pool[]}` with `{tid, name, common, iconic, family, order, count}`.

## 11. Data caveats - respect these

- **The farm is a 2 km radius, not 15 km.** Measured from the export: all 1,393 farm records
  sit inside a 0.55 x 0.32 km box, no more than 0.64 km from the centre. His next cluster of
  records is ~10 km away, so any radius in [0.7, 9] km returns exactly the same 1,393
  observations; 2 km sits in the middle of that gap. Pulling at 15 km returns **1,747**
  observations - roughly 350 records from a different site, a 25% inflation of every headline
  number. Earlier drafts of this spec specified `radius=15` for the observations refresh. That
  was wrong and would have silently redefined what "the farm" means on the first cron run.
- **The top level of the tree is `iconic_taxon_name`, not the taxonomic class.** 178 of 1,393
  observations have a real class that differs from the iconic label - Plantae -> Magnoliopsida
  (110), Fungi -> Agaricomycetes (19), and others - and the fold skips the class rank
  entirely. So for insects the tree really is class -> order -> family -> genus -> species,
  but for plants and fungi it is iconic -> order -> family -> genus -> species. Do not
  describe the product as a full 5 rank phylogeny across all life; it is not.
- 69 records are partial IDs (genus or family only), kept as explicit `stub` nodes
  ("Scutellaria sp.", "Curculionidae (undetermined)") so totals reconcile. Do not clean them
  away - the leaf count drops to 881 and the numbers stop adding up.
- **The CSV export must never be committed, and this repo is public.** An own-account iNat
  export carries `private_latitude`, `private_longitude` and `private_place_guess`, and they
  are populated for every record iNaturalist obscures: **87 across his account, 5 of them on
  the farm** - *Platanthera ciliaris* (yellow fringed orchid) and *Terrapene carolina
  carolina* (eastern box turtle). Obscuring exists to stop exactly those being collected, so
  republishing the true coordinates would undo it. `data/observations764712.csv` was purged
  from git history on 2026-07-31, before the first push; it lives outside the repo at
  `../observations764712.csv` and `.gitignore` blocks `*.csv`. No script reads it - it was
  always reference only. Earlier drafts of this document filed the 87 as a minor farm caveat
  relevant "if a map view is ever added" and asserted in §13 that all his data was already
  public. Both were wrong, and together they would have shipped the file.
- **What the built site does expose:** the farm centre, `33.18, -84.20`, and nothing else.
  No per-observation coordinates exist in any of the six JSONs - `county.json` is taxon
  aggregates only (id, names, rank, three counts, a flag) and carries no geography beyond
  the county and state place ids; `farm_data.json`
  observations carry `d m y cls g sci com tid q img url`. Verify before any future push:

      python3 -c "import re,pathlib; print(sorted(set(re.findall(r'\"(?:lat|lng)\":(-?\d+\.?\d*)', pathlib.Path('index.html').read_text()))))"

  `blacklight/index.html` exposes less: it does not carry the farm centre either. The same
  command pointed at it prints `[]`, and `build_blacklight.py` asserts that on every build.
- The farm boundary is a lat/lng radius, not an official iNat place, so a few edge records
  are approximate.
- "Species" as distinct `scientific_name` runs slightly higher than iNat's leaf species count.
  The reconciled figure is whatever `tree_data.json` reports as leaves (955 at 2026-07-31,
  1,551 at 2026-12-10).
- `life_taxa` is the authoritative life list count and `meta.life_list_species` is now derived
  from it. An older snapshot had 4,754 ids against a hand set 4,739 - fixed by construction,
  not by editing a number. At 2026-07-31 it read **4,381**: 4,276 species from `species_counts`
  plus his farm records folded in (4,872 at 2026-12-10). **4,276 and 4,381 are both correct and mean different
  things** - the first is what the endpoint returns, the second is what the gap subtraction
  must use, and §7 explains why the union is required. If a doc or a stat tile quotes one
  where the other belongs, that is the bug.

## 12. Verified against the live API, 2026-07-31

Both `--check` probes were run from Graham's machine. Results:

- **`species_counts` returns `taxon.ancestor_ids`.** Confirmed present. The family and order
  resolution in `fetch_gap_pool.py` works as designed.
- **Gap pool: 1,807 research-grade species within 15 km.** Comfortably enough to justify the
  tab. The exact gap count needs the full pull and the subtraction.
- **His life list via `species_counts` is 4,276 species**, not the 4,754 in the snapshot. The
  478 difference is genus- and family-rank IDs from the CSV export, which can never match a
  pool entry because the pool is also a species rollup. Both sides of the subtraction are now
  species rank, which is what makes it valid.
- **The retry path works.** One probe hit "Remote end closed connection without response" and
  recovered on retry 1 of 3.

Since verified, same day:

- **`fetch_gap_pool.py` has run in full.** 4 requests, 1,807 species, 0 without a resolved
  family (the rank cache was already warm). Numbers in §7.
- **`fetch_observations.py --dry-run` completed against the live API.** 1,405 observations /
  955 species / 4,381 life taxa, with no change against what was on disk, so the guards were
  not exercised in anger. The 4,381 is 4,276 from `species_counts` plus his farm records
  folded in - the union §7 needs is done in the fetcher, not at render time.
- **The offline photo fallback works.** With every HTTP request blocked, the tree renders and
  12 taxon photos fall back to the "photo offline" placeholder with zero JS errors.

**Deploy-time findings, 2026-07-31.** The three §13 settings of the time were checked rather than assumed,
and one of them was wrong out of the box:

- **Actions workflow permissions defaulted to `read`.** This is the failure §13 calls the
  nastiest - the weekly job would have run green, committed nothing, and the site would have
  quietly stopped updating. Set to `write` via
  `gh api -X PUT repos/OWNER/REPO/actions/permissions/workflow -f default_workflow_permissions=write`.
  Declaring `permissions: contents: write` in the workflow does **not** fix this; the repo
  setting is a ceiling, not a default.
- Pages source is `legacy` build type, branch `master`, path `/` - deploy-from-a-branch, as
  §2 requires. Confirmed with `gh api repos/OWNER/REPO/pages`.
- Repo is public.
- **A newly pushed workflow is not registered by the push that creates the repo.**
  `gh workflow run` returns "not found on the default branch" even though the file is present,
  parses, and Actions is enabled. A second push registers it. Do not go hunting for a YAML
  bug when this happens.

**What the first live runs found, 2026-07-31.** Three dispatches were watched end to end.

- **Actions runners CAN reach the iNat API.** The long-standing open question is closed:
  `total_results=1405` for observations and `4276` for `species_counts`, `ancestor_ids`
  present on both, straight from the runner. No proxy, no allowlist, nothing needed.
- **The pool was not deterministic, and it hid the fact.** `gap_pool.json` sorted on
  `-count` alone. The median nearby count is 1, so most of the file is ties, and ties held
  whatever order the API returned. The file changed on every run even when no record had -
  which meant the "nothing changed" guard could never fire, the cron would have committed
  noise weekly, and a real change would have been indistinguishable from reordering in the
  diff. Now sorted on `(-count, name)`; two live pulls produce byte-identical output. The
  ranking is unaffected, since rank comes from weight and count, not file position.
- **A bare `git push` in CI loses the whole run.** Two dispatches overlapped and the second
  was rejected with "fetch first" *after* completing the pull, rebuild and verification. The
  commit step now rebases and retries. A weekly cron rarely races itself; it races a human
  pushing at the wrong moment just as easily.
- **Node 20 deprecation warnings** on `checkout@v4`, `setup-python@v5` and
  `upload-artifact@v4`. Cosmetic today, but the pinned majors will need bumping.

Still unverified:

- Whether `fetch_observations.py`'s empty-file and >10% shrink guards fire correctly. They
  have never been triggered, only read. The obvious test - pointing the fetcher at a bogus
  user - would also mean deliberately writing a broken `farm_data.json`, so it has been left
  alone rather than faked.

Since verified: the **scheduled** trigger fires. 19 Sunday runs from 2026-08-02 to
2026-12-06, 18 green. GitHub deprioritises cron under load, so runs start late, sometimes
by hours (the 2026-12-06 run started at 15:37 UTC). The one failure, on 2026-12-06, was the
push being rejected by the new `master` ruleset; §13 has the fix.

## 13. Prerequisites and verification

**Environment.** Verified working on macOS, Python 3.9.6, git 2.50.1, 2026-07-31.

- **Python 3.9+ and nothing else.** Every import across all six scripts is stdlib -
  `argparse, collections, datetime, json, math, pathlib, random, sys, time, urllib`. No pip
  install, no requirements.txt, no virtualenv needed to run the pipeline. Keep it that way:
  a new third-party dependency also has to be installed on the CI runner.
- **Network egress to `api.inaturalist.org`** for steps 0, 1 and 4. If this is blocked the
  failure looks like a code bug. It is not. Diagnose it in five seconds with
  `python3 scripts/fetch_observations.py --check`.
- **A headless browser, for verification only.** Not installed by default and not needed by
  the pipeline:

      pip3 install --user playwright && python3 -m playwright install chromium

  (A `.venv` is tidier if you prefer; it is a dev-only tool either way.)
- **`gh` authenticated**, for creating the repo and configuring Pages. Run `gh auth status`
  first. Never handle tokens in this repo - the pipeline needs no credentials and none should
  ever be added. The workflow holds exactly one secret, `REFRESH_DEPLOY_KEY`, and uses it only
  to push (setting 4 below); it never reaches a script.

**Four GitHub settings that fail if wrong** (the first three silently):

1. **Repo must be public** or free Pages will not serve it. His *observations* are already
   public, but **his CSV export is not** - see the warning below before you push anything.
2. **Pages source = "Deploy from a branch."** An Actions-based Pages deploy never fires,
   because a push made with the default `GITHUB_TOKEN` does not trigger other workflows.
3. **Actions workflow permissions = read and write.** Some account defaults are read-only, and
   the weekly cron commits refreshed JSON back. Wrong here, the workflow runs green, commits
   nothing, and the site quietly stops updating. This is the nastiest of the three.
4. **The refresh must be allowed to push past the `master` ruleset.** The
   `agent-permissions-main` ruleset (added 2026-12-06) requires a pull request plus the
   `checks` and `guard` status checks; admins bypass it only through a pull request. GitHub
   refuses GitHub Actions itself as a ruleset bypass actor (HTTP 422, "must be part of the
   ruleset source or owner organization"), so the refresh pushes with a write deploy key:
   - a deploy key "Weekly refresh push" with write access on the repo;
   - its private half as the Actions secret `REFRESH_DEPLOY_KEY`;
   - `DeployKey` (bypass mode always) on the ruleset's bypass list;
   - `actions/checkout` in `refresh.yml` given `ssh-key: ${{ secrets.REFRESH_DEPLOY_KEY }}`.

   Set up and proven 2026-12-10: a manual run pushed "Weekly refresh 2026-12-10". This one
   fails loudly - the run goes red at the commit step and the site stays on the last good
   data. Anything holding that key can push to `master` without the checks; only workflows
   in this repo can read the secret, and a workflow change needs an admin merge, because
   `guard` fails every pull request that touches `.github/`.

**Tool permissions.** The repo carries no `.claude/settings.json`; it was removed on
2026-10-24 (`d9f086e`). Agent rules live in `AGENTS.md`, which `CLAUDE.md` imports. Changes
to `master` go through a pull request (setting 4 below).

**No MCP connector is required.** The iNat API is public read over plain HTTP with no auth.
If something proposes adding a connector or an API key for iNaturalist, it has not read §5.

**Verification checklist.** Before calling any change done:

- `python3 scripts/build_tree.py` - **the reconciliation assertions pass**. Do not check the
  printed counts against any figure written in this document; every one of them is a dated
  snapshot and Roy is actively logging, so a mismatch is the expected outcome, not a
  regression. What must hold is that every parent equals the sum of its children and the root
  equals `meta.total_obs`. The script says `totals reconcile at every level: OK` when it does.
- `python3 scripts/build_interest.py` - classes, families and genera all scored, coverage
  reported.
- `python3 scripts/build_pages.py` - offline safety assertions pass.
- `python3 scripts/build_blacklight.py` - its assertions pass and it prints
  `records reconcile with tree_data.json`.
- `python3 scripts/screenshot.py --tabs index.html explore/*.html blacklight/index.html` -
  shoots each page and, with `--tabs`, every `[data-tab]` on it. A page that defines
  `window.__selfcheck` is also asked whether it works; the game page is one canvas, so a
  count of marks cannot tell (§17.4). Separates real console errors from the expected
  offline photo failures, flags a page that renders zero marks, and exits non-zero so it can
  gate a build. PNGs land in `shots/`, which is **gitignored** - attach them, do not expect
  them in `git status`. A real click is tried first and a DOM click is the fallback, so
  controls nested inside a not-yet-active panel (the Tree of Life view toggle) are reachable.
- `python3 scripts/build_pages.py --gap-top 30` - the gap ranking still looks sane and the
  top-50 mix still matches §7's table for the population you are measuring.
- Confirm the palette still comes from custom properties, not raw hex (§9 has the grep).
- Confirm no duplicate DOM ids in `index.html` - the merged page's one structural hazard:

      python3 -c "import re,collections,pathlib; \
      print([k for k,v in collections.Counter(re.findall(r'\sid=\"([^\"]+)\"', \
      pathlib.Path('index.html').read_text())).items() if v>1] or 'no duplicates')"

## 14. Parked, not forgotten

Explored and deliberately left out of v1. `archive/explorations.html` holds working
implementations of the first two.

- **Radial dendrogram** - a collapsible class -> genus -> species tree. Was the leading
  candidate to replace the sunburst before the Explorer/Sunburst pair was chosen.
- **Seasonal co-occurrence graph** - a force directed view linking genera Roy logs on the
  same days. This shows something neither taxonomy view can: field session associations.
  The strongest candidate for a future tab. Label it carefully if it ships - it means
  "logged together", not "found together ecologically", and one big mothing night links
  every moth photographed that evening.
- Per species phenology (emergence weeks rather than class x month), a within property map
  view, a 2023-2026 time scrubber, a Cerambycidae focus mode, and "new this year" highlighting.

## 15. Rate limits and fair use

From iNaturalist's [API Recommended Practices](https://www.inaturalist.org/pages/api+recommended+practices),
checked 2026-07-31. These are their words, not our guesses:

- **"about 1 per second, and around 10k API requests a day."** Over that returns HTTP 429,
  and "we may block IPs that consistently exceed these limits."
- **"Downloading over 5 GB of media per hour or 24 GB of media per day may result in a
  permanent block."**
- **"Please use a single IP address for fetching data."**
- A custom User-Agent identifying the application is requested.
- For bulk data they would rather you use an observation export or the weekly GBIF dataset
  than many API requests.

How this project complies:

- `DELAY = 1.1` s in `inat.py`, i.e. ~55 req/min before latency. Their forum carries repeated
  reports of 429s at exactly 60/min with ~55 given as the safe target, so the margin is
  deliberate. **Do not lower DELAY to make a run faster.**
- Request budget per full run: ~17 for observations and the life list, ~32 for taxonomy on a
  cold cache (5 on a warm one), ~50 for gap pool ranks on a cold cache, 4 for the pool
  itself. Roughly 100 cold, a handful warm. Against 10k/day that is negligible - but it is
  the reason no script should ever loop per-record instead of per-batch.
- `get()` honours `Retry-After` on a 429 and otherwise backs off exponentially with jitter,
  capped at 120 s, 5 attempts. A 4xx that is not 429 fails immediately rather than retrying
  into a wall.
- Every fetcher caches and checkpoints, so re-runs cost near zero. This is a rate-limit
  measure as much as a convenience one.

**Media bandwidth is the limit with real teeth, and it is the one this design touches.** The
pages hotlink taxon photos directly from iNat's S3 bucket rather than caching them, so every
page load draws on their media bandwidth rather than ours. At Roy-and-Graham scale that is
irrelevant. If this URL ever circulates in a naturalist group it stops being irrelevant, and
the penalty is a permanent block, not throttling. If traffic ever becomes non-trivial, cache
the thumbnails into the repo at build time instead.

**Known deviation:** they ask for a single fetching IP; GitHub Actions runners rotate. Our
weekly volume is ~100 requests, so this is noted rather than mitigated. If it ever matters,
move the refresh to a fixed-IP runner.

**Their preference for exports over the API is acknowledged and deliberately not followed**
for observations: iNat generates CSV exports on request and emails them, which CI cannot
automate. The API is the only automatable source. Our volume is ordinary API use, not bulk
extraction.

## 16. County records and the richness estimate

Added 2026-08-11. Two features that answer questions the rest of the atlas cannot: not
"what is here" but "what does having it here mean", and "how much is left".

### 16.1 What the property has contributed

`fetch_county.py` -> `data/county.json` -> the **County Records** tab.

| figure | value at 2026-08-11 |
|---|---|
| Lamar County taxa, all observers, all time | 1,896 |
| ...recorded by Roy | 1,024 (54%) |
| County observations, all observers | 5,480 |
| ...his | 1,904 (35%) |
| Taxa whose only county records are his | **607** |
| ...that are species rank AND on the farm - what the tab lists | **483** |
| Georgia taxa, all observers | 23,590 |

**Sole-observer status is decided by lineage, never by taxon id.** `species_counts` reports
each observation at the finest rank available *within that query*, so his genus-level
`Xanthotype` and someone else's `Xanthotype urticaria` come back as unrelated ids for one
lineage. A taxon of his counts as sole only when no other observer's taxon touches its
lineage in either direction - not the same taxon, not a descendant, not an ancestor. The
ancestor case is deliberately conservative: another observer's genus-only record might be
his species, so it counts as *not* sole. The figure understates.

**The invariant that caught it.** Id-only matching claimed 669. His taxa and other people's
are both subsets of the county's, so `|his| + |others| - overlap` cannot exceed
`|county|` - and 669 implies a union of 1,940 taxa inside an 1,896-taxon county. The
lineage-aware 607 gives 1,880. `fetch_county.py` asserts this on every run; the guard was
proven by deliberately reverting to id-only and confirming it exits non-zero.

**Three API behaviours this depends on, all measured rather than assumed:**

- `not_user_id` works and takes a numeric id only; `user_id` is silently ignored on
  `species_counts` while `user_login` is honoured. Getting this wrong returns 0 results,
  not an error.
- **`ancestor_ids` ends with the taxon's own id.** Rolling counts up to ancestors *and*
  adding the taxon separately double-counts everything. The first draft shipped exactly
  that, turning 1 record into 2 and making four species look like Georgia endemics.
- **`species_counts` reports leaf taxa only.** An observation identified no further than a
  genus is absent from it entirely. Three of the four Lamar hickory records are genus-level
  and do not appear, which is why the endpoint says the genus *Carya* has 1 county record
  and 4 statewide where `/observations` returns 4 and 7,309.

That last one is why **the tab lists species rank only**. 66 farm taxa resolve to a row
above species and are excluded because their counts cannot be trusted; a further 93 have no
county row at all (88 still `needs_id`) because they are partial identifications the
species aggregation absorbs. Both counts are shown in the tab rather than dropped silently
- the same treatment §11 gives the tree's stub nodes. The 855 species that remain were
checked against `/observations` taxon by taxon, and 12 randomly sampled sole-observer
claims verified with zero false positives.

**Obscured species are never flagged sole.** iNaturalist hides the coordinates of
collection-target species, and "the only record in the county" is a scarcity signal
published beside a farm whose address is in the page header - the exact inference the
obscuring exists to prevent. *Platanthera ciliaris*, the yellow fringed orchid, is the live
case: iNat obscures it and Roy is its only Lamar observer. `obscured_taxa()` finds them and
`build()` strips the flag. Three traps, all hit while writing it:

- **The obscured-observation query returns whatever rank each record was identified to**,
  including bare `Animalia`. Suppressing by lineage against that set removed **573 of 606**
  sole taxa, because `Animalia` is an ancestor of nearly every insect on the farm. Hence
  the species-or-finer filter, and a guard that exits rather than publish a gutted headline
  when suppression exceeds 5% of the sole set.
- **`taxon.conservation_status` (singular) and `taxon.threatened` are both null for the
  orchid.** The signal lives in `conservation_statuses` (plural), whose global entry sets
  `geoprivacy: "obscured"`. Testing the singular field let the one species that motivated
  the guard straight through.
- It only removes the *flag*. The species still appears in the tab with its counts; it is
  no longer advertised as unique to this property.

**A related caveat that predates this work:** because obscured coordinates are fuzzed,
those records fall outside the 2 km farm query and never reach `farm_data.json` at all. The
farm species list therefore under-reports obscured species - the orchid is in his Lamar
County records but not in the farm snapshot. §11 covers coordinate *leakage*; this is the
completeness side effect of the same mechanism.

`county.json` also carries a `pool` of 861 taxa other people have recorded in the county
and he has not. That is what the gap checklist's disabled county scope needs - but it has
no family or order names attached, which the §7 interest weighting and the group filter
both require, so enabling that option means resolving ancestry for the pool first.

### 16.2 How much is left - Chao2

`richness()` in `build_pages.py`, drawn as a dashed reference line and 95% band on the
Overview accumulation curve.

```
q1, q2 = species recorded on exactly 1 and exactly 2 sampling DAYS
S_est  = S_obs + ((m-1)/m) * q1(q1-1) / (2(q2+1))       bias-corrected Chao2
```

At this snapshot: 1,014 found of an estimated **2,181**, so **46%**, 95% interval
1,961-2,452, from q1=697 and q2=206 across m=248 recording days.

**The sampling unit is the day, not the observation.** That is the whole reason this is
Chao2 rather than Chao1: one sheet night contributed 58 species on 2026-06-13, and
abundance-based Chao1 would treat each photo as an independent draw. Both are computed
because on this data they agree to within 0.9% (2,181 vs 2,162), which is useful evidence
that the estimate is not an artefact of the choice.

**It is a floor, not a forecast.** Chao estimators assume a closed population sampled at
random. A working farm is not closed, and Roy photographs what interests him, at a light
sheet, in warm weather. Both violations hide species rather than invent them, so the true
richness is likely higher - which is what a Chao2 figure is formally defined to be, a lower
bound. It says nothing about *when* anything will be found, which is why it is drawn as a
flat band and never as an extrapolated curve. The bias-corrected form is used rather than
the classic `q1^2/(2*q2)` so the cron cannot divide by zero in a future week.

## 17. Blacklight Night

Added 2026-11-16. A second page, not a seventh tab: `blacklight/index.html`, a one-page
canvas game over the same records. The visitor picks a night of the year on a slider, a lit
sheet fills with the insects and arachnids Roy logged on the farm within 7 days of that
date in any year, and tapping one logs it in a notebook and shows a specimen label with a
link to his iNaturalist observation.

**Status: deployed.** It reached `master` on 2026-11-16 with the merge that added step 6,
and the atlas header has linked to it since. §17.2 and §17.3 still have no recorded
decision from Graham; the page ships with both as built.

**Its audience is any visitor, which §2 does not say.** §2 locks the atlas as a tool for
Roy. This page is the first thing on the site made for someone else, at Graham's request.
It is linked from the atlas header and changes nothing about the atlas itself.

### 17.1 What it reads and what it ships

`build_blacklight.py` (step 6, offline) reads `farm_data.json` and `taxonomy.json`, keeps
the observations whose iconic group is Insecta or Arachnida, and composes a payload the
same way step 5 does - aggregates, not a dump. It also reads `tree_data.json`, for one
number to reconcile against.

```
meta      generated, farm, years[min, max]
orders[]  families[]          name tables, sorted
taxa[]    i  taxon id          o  index into orders     d[]  dates logged, YYYYMMDD ints
          s  scientific name   f  index into families   u[]  observation id for each date
          c  common name       r  rank, "" for species
```

`d` and `u` pair up, one entry per record. The label prints the record nearest the chosen
night and its link opens that same observation; an earlier draft carried only the latest
observation id per taxon, so the date on a label and the page behind its link could
disagree. One id per record costs 18.9 KB.

At the 2026-11-15 snapshot: **1,248 taxa, 2,880 records, 19 orders, 191 families**, dated
like every other count here and stale after the next refresh. The invariant is that the
records in the payload equal the Insecta and Arachnida observations in `farm_data.json`
**and** the Insecta + Arachnida count at the top of `tree_data.json`, a number step 3
produces and asserts on its own. Comparing against the tree is what makes the check able to
fail; the first version compared one loop with itself.

**What a visitor sees is a weighted draw, and the weight is not proportional.** A taxon is
in the night's pool if it has a record within 7 days of the date in any year, and it is
picked with weight `sqrt(records in that window)`. A taxon logged 16 times lands about 4
times as often as one logged once, not 16 times. Say "more often" in any text about it,
never "in proportion"; the notebook panel says "Common ones turn up more often".

What the build asserts, and how far each assertion goes:

- **No coordinates, not even the farm centre.** The script never reads `meta.lat` or
  `meta.lng`, the payload's fields are whitelisted, and the page's code may not contain
  the words `lat`, `lng`, `lon`, `latitude`, `longitude`, `coords` or `geolocation`.
- **Nothing is fetched.** No script, stylesheet, font or image is loaded from anywhere; the
  only URL in the page is the prefix of the observation link on a label. It does not
  hotlink taxon photos, so it adds nothing to the media bandwidth §15 worries about. This
  is enforced by a case-insensitive **deny list** (`DENY` in the script: script `src`, the
  elements that load or send, CSS `@import` and `url()`, `fetch` and its relatives) plus an
  allow list for `href` values and URLs. It catches a careless edit. It is not a proof:
  code written to get round it, such as `window['fe' + 'tch']`, would pass.
- **The checks read the page's code, not its data.** The payload is inert JSON that the
  page only ever writes as text, so a common name containing `http://` does not fail the
  weekly refresh. The JSON block is written with no `<` in it at all.
- **Dates are real calendar days and no observation appears twice.** A date the browser
  cannot place would otherwise drop a record from every night without a word.
- **The drawings are not likenesses.** Each insect is generated in the browser from its
  family and name. The notebook panel says so, and says that the records do not show which
  insects came to a light. Do not reword the page to imply either. (Not an assertion; a
  rule for whoever edits the text.)
- **Sorted output.** Taxa sort on `(name, id)`, each taxon's records on `(date, observation
  id)` and the name tables alphabetically, so the file depends on the records and not on
  the order the API returned them (§12).

**The game has 365 nights.** 29 February is folded into the 28th, so on a leap day the
button reads "Tonight, 28 Feb". That is the night the sheet shows.

**A failure in step 6 stops the whole weekly commit, atlas included.** That is the
workflow's existing rule - nothing is committed unless every step and the render check
pass - applied to one more step. The cost is that a fault in the game page can hold back
an atlas refresh until someone looks; the failure is loud, and the site stays on the last
good data.

Links between the two pages are relative and name the file (`blacklight/index.html`,
`../index.html`), so they work from a double click, on GitHub Pages under its repo path
and at a domain root alike.

### 17.2 Web storage - PROPOSED EXCEPTION, PENDING GRAHAM'S OK

**This is not a decision yet.** §9 says "no web storage" and `build_pages.py` asserts it.
Only Graham can change that rule, and he has not answered. Until he does, treat this
section as a proposal that happens to be the current build.

The proposal: `blacklight/index.html`, and only that page, may use `localStorage` under the
single key `blacklight.book` to keep the visitor's notebook across visits.

- **Why it is worth an exception here and was not for dark mode.** Losing a theme toggle
  costs one click. The notebook is the game's progress - about 1,250 taxa to find over many
  visits - and without storage every reload starts from zero.
- **What is stored:** taxon ids the visitor tapped, each with a stamp, and the stamp of
  the last Clear notebook. Nothing about Roy's records beyond what the page already ships, nothing
  that identifies the visitor, and it never leaves the browser. The notebook panel says
  this in plain words and has a Clear button.
- **It degrades, it does not break.** Reads and writes are in try/catch. With storage
  blocked the game runs with a notebook that lasts until the page closes, and the panel
  says that instead. Verified in a browser with `localStorage` made to throw. If storage
  works but holds something unreadable, the page starts a fresh notebook and says it is
  saved, because the next tap does save it.
- **Two tabs share one notebook.** Each save merges this tab's copy with the stored one
  instead of writing over it, and a `storage` event keeps an open tab in step with the
  other. Clear notebook writes a stamp as `_cleared`, and a merge keeps only entries
  stamped after the latest clear either copy knows of - so a tab that never heard about a
  clear cannot bring the erased entries back with its next save.
- **The stamps are a logical clock, not the wall clock.** They start from `Date.now()`,
  but a new entry is always stamped above everything the notebook holds and a clear at or
  above every entry. A device clock that jumps back after a Clear therefore cannot make a
  new entry look older than the clear and get dropped, which the first version did.
- **Ids that leave the payload stay stored but are not counted.** When Roy refines a
  genus-level record its taxon id changes at the next refresh. The button and the panel
  both count only ids the page still has.
- **It is confined by an assertion, not by intent.** `build_blacklight.py` fails the build
  if the page's code mentions `sessionStorage`, `indexedDB`, `cookieStore`, `caches` or
  `document.cookie`, or uses `localStorage` anywhere except to get and set that one key. `build_pages.py` is
  untouched, so the atlas and both `explore/` pages still ship with none.

**If the answer is no:** set `PERSIST_NOTEBOOK = False` at the top of
`scripts/build_blacklight.py` and rebuild. That swaps in the in-memory notebook, and the
same assertion then requires the page to contain no web storage at all, like the atlas.
Nothing else changes; then delete this section's proposal and the pending line in §9.
**If the answer is yes:** replace the two "pending" notes (here and §9) with the date.

### 17.3 Fonts - vendored and inlined, no CDN

The page was first written against Google Fonts' stylesheet. §9 forbids a CDN, so the six
faces it uses are vendored in `scripts/vendor/fonts/` and inlined as `data:` URIs by step
6, the same pattern as `vendor/d3.v7.min.js`:

| family | faces | file |
|---|---|---|
| Spectral | 500, 400 italic, 500 italic | three files, ~15 KB each |
| Schibsted Grotesk | 400 and 600 | one variable file, 47 KB |
| DM Mono | 400, 500 | two files, ~9 KB each |

These are the **latin subset** files Google Fonts serves, fetched 2026-11-16: 108 KB on
disk, about 144 KB once base64 encoded, which is why the page is ~380 KB rather than
~240 KB. All three families are under the SIL Open Font License; the licence texts sit
beside the files as `OFL-*.txt` and must stay there, since the licence requires it for
redistribution. The page embeds the fonts but cannot hold the licence texts, so step 6
writes a comment into it naming the three copyright holders, the licence and where its
text is. A character outside the latin subset falls back to the system stack the
CSS already names.

**Graham has not confirmed this choice either.** It was the default asked for. The
alternative is to delete `scripts/vendor/fonts/`, empty `FACES` in `build_blacklight.py`
and let the CSS fall back to Georgia, the system sans and the system monospace: 144 KB
lighter, no licence files, and a plainer page.

### 17.4 Verification

- `python3 scripts/build_blacklight.py` passes its assertions. Each one was shown to fire
  on 2026-11-16 by feeding the script 26 broken templates and data sets (uppercase and
  attribute-order variants of an external script, `<img>`, `URL(`, `fetch`, a second
  storage key, a stray link, a coordinate, a duplicate record, an impossible date, a tree
  that disagrees); all 26 failed, and a common name stuffed with `http://`, `</script>`
  and `<!--<script>` built and stayed inert.
- `python3 scripts/screenshot.py blacklight/index.html` loads it in a real browser. The
  page is a single canvas, so the "rendered no marks" test in `screenshot.py` can never
  fail on it. The page therefore exposes `window.__selfcheck()`, which returns a sentence
  when there are no taxa, the night's pool is empty, or nothing is on the sheet, and
  `screenshot.py` fails any page whose self check returns one. Proven 2026-11-16 by
  feeding it a copy with an empty payload and a copy whose script throws: both failed, the
  real page passed.
- Driven in headless Chromium at 1440x900 and 375x812 on 2026-11-16: insects land, a tap
  opens the label with a valid observation link, the slider and both jump buttons move the
  night, the notebook opens, persists across a reload and clears, all six font files load
  from the page, no request leaves the page, no console errors.
- Two independent reviews on 2026-11-16 found defects that were each reproduced, fixed and
  re-checked: the notebook count against stale ids, a tap during a slider move, the label
  link, the storage message, two tabs overwriting each other, the label card covering
  controls at 375x812, 320x568 and 812x375, keyboard focus in the notebook, and the
  assertions above. A second pass found four smaller ones, also fixed: a font count that
  read the data, the label's link and close button scrolling out of reach on small
  screens, Clear undone by a stale tab, and a wrong figure in a comment.

**Not verified:** sound (the toggle runs without error, but a headless browser has no
audio device, so nobody has heard it from this build), a real phone as opposed to a
phone-sized viewport - including the safe-area padding, which only a notched phone shows -
Safari and Firefox, and a screen reader. (Step 6 on a GitHub runner is now proven: it has
passed in every weekly refresh since 2026-11-22.)

**What the label shows, and where.** Every label has the name, the scientific name or
rank, order and family, the printed specimen label, the months seen, the record count and
the link. Months seen and record count are required at phone width too.

- The card never covers a control. Its close button and name sit in a head and its link
  in a foot, and neither scrolls; only the body between them can.
- On a screen where the full label would not fit, or would hide more than 60% of the
  sheet, the card opens **brief**: the months and the count are folded away and a **More**
  button appears in the foot. More unfolds them inside the card, whose body then scrolls
  to them; Less folds them again. It works by tap and by keyboard, carries
  `aria-expanded`, and every new label starts folded. A resize keeps the visitor's choice.
- Checked 2026-11-16 on six labels each at 320x568, 360x640, 360x800, 375x667, 375x812,
  390x844, 568x320, 667x375, 812x375 and 1440x900: months and count can be seen on every
  label, and the close button, name and link stay on screen. Which labels open brief
  depends on the screen and the label: nearly all of them on the smaller phones and on any
  phone held sideways, only the taller ones (two flags, a two-line name) at 375x812 and
  390x844, none at 1440x900.
- With a label open, the least of the sheet left visible across eight labels was 60% at
  375x812, 35% at 390x664, 46% at 667x375 and 63% at 812x375.

**Known and left alone:** at 320x568 the two bars take 309 of the 568 px, and a label
with a two-line name covers nearly all of what is left of the sheet; it closes with the
button or a tap beside it. At 568x320 the body of the card is about 65 px tall, so the
printed label scrolls inside it. At 400% zoom on a very small window (320x256) the canvas is
taller than its box and most insects cannot be tapped.

**For whoever checks a deploy:** the live site answers an unknown path with HTTP 200 and
the atlas, so a 200 from `/blacklight/` proves nothing. Check the page title, which is
"Blacklight Night · Beetlewood Farms North".
