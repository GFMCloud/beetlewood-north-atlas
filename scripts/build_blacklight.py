#!/usr/bin/env python3
"""Step 6 - build blacklight/index.html, the Blacklight Night game.

A second page beside the atlas, not a tab of it. The visitor picks a night of the year
and a lit sheet fills with the insects and arachnids Roy logged on the farm within a week
of that date. BUILD_SPEC section 17.

The shipped page is GENERATED. Edit scripts/templates/tpl_blacklight.html, then re-run
this; a hand edit to blacklight/index.html is overwritten by the next weekly refresh.

Placeholders the template carries, each exactly once:
    /*__BLACKLIGHT__*/      the composed payload built below
    /*__FONTS__*/           @font-face rules, the vendored woff2 files as data URIs
    /*__NOTEBOOK_STORE__*/  the notebook store, see PERSIST_NOTEBOOK

THE PAYLOAD IS COMPOSED, NOT DUMPED, the same way step 5 does it. Per taxon it carries a
name, a common name, order and family as indexes, and for each time it was logged the
date and the observation id. Nothing else leaves farm_data.json, and NO COORDINATES ARE READ
OR WRITTEN: farm_data.json has none per observation and this script never touches
meta.lat or meta.lng. The whitelist assertion in compose() keeps it that way.

Usage:
    python3 scripts/build_blacklight.py
"""
import base64
import collections
import re
import sys

from build_pages import ROOT, TPL, dump, load

OUT = ROOT / "blacklight" / "index.html"
FONTS = ROOT / "scripts" / "vendor" / "fonts"

# What comes to a sheet. Everything else Roy logs (plants, birds, fungi) stays in the atlas.
KEEP = ("Insecta", "Arachnida")

# PENDING GRAHAM'S OK - BUILD_SPEC section 17.2. Section 9 says "no web storage" and
# build_pages.py asserts it for the atlas pages. This page keeps the visitor's notebook
# in localStorage under one key so it survives a reload. True ships that. False ships a
# notebook that lasts until the page is closed, and the build then asserts the page has
# no web storage at all, exactly like the atlas. Nothing else needs to change either way.
PERSIST_NOTEBOOK = True
STORE_KEY = "blacklight.book"

STORE_PERSIST = """let book = {}, kept = false;
function readStore(){          // the stored notebook, or null when storage is unavailable
  let raw;
  try { raw = localStorage.getItem('%(key)s'); kept = true; } catch(e) { kept = false; return null; }
  // Storage works but holds something unreadable: start a fresh notebook. `kept` stays
  // true because the next save does replace it, and the panel must say what happens.
  try { const v = JSON.parse(raw || '{}'); return v && typeof v === 'object' && !Array.isArray(v) ? v : {}; }
  catch(e) { return {}; }
}
function saveBook(replace){    // replace is true only for Clear notebook
  // Another tab may have logged since this one loaded. Fold its entries in rather than
  // writing this tab's copy over them.
  if (!replace) { const other = readStore() || {}; for (const k of Object.keys(other)) if (k !== '__proto__' && !Object.prototype.hasOwnProperty.call(book, k)) book[k] = other[k]; }
  try { localStorage.setItem('%(key)s', JSON.stringify(book)); kept = true; } catch(e) { kept = false; }
}
book = readStore() || {};
window.addEventListener('storage', e => { if (e.key === '%(key)s' || e.key === null) { book = readStore() || {}; bookChanged(); } });""" % {"key": STORE_KEY}

STORE_MEMORY = """let book = {};
const kept = false;
function saveBook(){}"""

# (file, family, style, weight). The latin subset of each face the CSS asks for, from
# Google Fonts, all under the SIL Open Font License - the OFL-*.txt files beside them.
# Schibsted Grotesk is one variable file that serves both weights.
FACES = [
    ("DMMono-400.woff2", "DM Mono", "normal", "400"),
    ("DMMono-500.woff2", "DM Mono", "normal", "500"),
    ("SchibstedGrotesk-400-600.woff2", "Schibsted Grotesk", "normal", "400 600"),
    ("Spectral-500.woff2", "Spectral", "normal", "500"),
    ("Spectral-400-italic.woff2", "Spectral", "italic", "400"),
    ("Spectral-500-italic.woff2", "Spectral", "italic", "500"),
]

# The only absolute URL the page may contain: the prefix of the link on a specimen label,
# which a visitor chooses to follow. The page itself loads nothing.
LINKS_ALLOWED = {"https://www.inaturalist.org/observations/"}

TAXON_KEYS = {"i", "s", "c", "o", "f", "r", "d", "u"}


def obs_id(o):
    return int(o["url"].rsplit("/", 1)[1])


def compose(farm, taxonomy):
    """farm_data + taxonomy -> the payload, and the counts the build prints."""
    by_taxon = collections.defaultdict(list)
    kept = undated = 0
    for o in farm["observations"]:
        if o.get("cls") not in KEEP:
            continue
        kept += 1
        if not o.get("d"):
            undated += 1            # cannot land on a night of the year
            continue
        by_taxon[o["tid"]].append(o)

    rows = []
    for tid, obs in by_taxon.items():
        t = taxonomy.get(str(tid))
        if t is None:
            sys.exit(f"ERROR: taxon {tid} is in farm_data.json but not in taxonomy.json. "
                     f"Run scripts/fetch_taxonomy.py (step 1) first.")
        # (date, id), not date alone: 35 taxa were logged twice on one day, and a tie left
        # in input order would make the file depend on the order the API returned.
        obs.sort(key=lambda o: (o["d"], obs_id(o)))
        chain = t.get("chain") or {}
        rows.append({
            "s": t["name"],
            "c": obs[-1].get("com") or t.get("common") or "",
            "order": (chain.get("order") or ["Unplaced"])[0],
            "family": (chain.get("family") or [""])[0],
            # the card says "identified to genus" for anything that is not a species
            "r": "" if t.get("rank") == "species" else (t.get("rank") or ""),
            "d": [int(o["d"].replace("-", "")) for o in obs],
            # one observation id per date above, so a label can link to the very record
            # it prints rather than to the latest one
            "u": [obs_id(o) for o in obs],
            "i": tid,
        })
    # Sorted, so the file depends on the records and not on the order the API returned
    # them in - the lesson BUILD_SPEC section 12 records for gap_pool.json.
    rows.sort(key=lambda r: (r["s"], r["i"]))
    orders = sorted({r["order"] for r in rows})
    families = sorted({r["family"] for r in rows})
    oi = {n: k for k, n in enumerate(orders)}
    fi = {n: k for k, n in enumerate(families)}
    taxa = [{"i": r["i"], "s": r["s"], "c": r["c"], "o": oi[r["order"]],
             "f": fi[r["family"]], "r": r["r"], "d": r["d"], "u": r["u"]} for r in rows]

    m = farm["meta"]
    payload = {
        "meta": {"generated": m["generated"], "farm": m["farm_name"],
                 "years": [m["year_min"], m["year_max"]]},
        "orders": orders, "families": families, "taxa": taxa,
    }

    # CHECK BEFORE WRITING, like every other step.
    records = sum(len(t["d"]) for t in taxa)
    assert taxa, "no insect or arachnid taxa in farm_data.json - refusing to build an empty sheet"
    assert records + undated == kept, \
        f"records do not reconcile: {records} in the payload + {undated} undated != {kept} kept"
    assert set(payload) == {"meta", "orders", "families", "taxa"}
    assert set(payload["meta"]) == {"generated", "farm", "years"}, "meta carries an extra field"
    for t in taxa:
        assert set(t) == TAXON_KEYS, f"taxon {t.get('i')} carries an unexpected field"
        assert t["d"] and all(19000101 <= d <= 21001231 for d in t["d"]), f"bad date on {t['s']}"
        assert len(t["u"]) == len(t["d"]) and all(u > 0 for u in t["u"]), \
            f"observation ids do not pair with dates on {t['s']}"
    ids = [u for t in taxa for u in t["u"]]
    assert len(ids) == len(set(ids)), "an observation appears twice in farm_data.json"
    return payload, {"taxa": len(taxa), "records": records, "undated": undated,
                     "orders": len(orders), "families": len(families)}


def font_css():
    """@font-face rules with the vendored files inlined. No CDN - BUILD_SPEC section 9."""
    rules = []
    for name, family, style, weight in FACES:
        p = FONTS / name
        if not p.exists():
            sys.exit(f"ERROR: scripts/vendor/fonts/{name} is missing - it is vendored, "
                     f"restore it from git.")
        raw = p.read_bytes()
        assert raw[:4] == b"wOF2", f"{name} is not a woff2 file"
        b64 = base64.b64encode(raw).decode("ascii")
        rules.append(f"@font-face{{font-family:'{family}';font-style:{style};"
                     f"font-weight:{weight};font-display:swap;"
                     f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}")
    return "\n".join(rules)


def build(persist=PERSIST_NOTEBOOK):
    """Return (page text, counts). Writes nothing."""
    payload, counts = compose(load("farm_data.json"), load("taxonomy.json"))
    src = (TPL / "tpl_blacklight.html").read_text()

    tokens = (("/*__BLACKLIGHT__*/", dump(payload)),
              ("/*__NOTEBOOK_STORE__*/", STORE_PERSIST if persist else STORE_MEMORY),
              ("/*__FONTS__*/", font_css()))
    for token, _ in tokens:
        if src.count(token) != 1:
            sys.exit(f"ERROR: tpl_blacklight.html must hold {token} exactly once, "
                     f"found {src.count(token)}")
    page = src
    for token, value in tokens:
        page = page.replace(token, value)
        # `src` is the page with the fonts left out: the text checks below run on it, so
        # 150 KB of base64 can neither hide a hit nor fake one.
        src = src.replace(token, "" if token == "/*__FONTS__*/" else value)

    # The same offline-safe convention build_pages.py enforces, plus the things this page
    # could get wrong that the atlas cannot. CHECK BEFORE WRITING.
    assert "/*__" not in page, "blacklight/index.html has an unfilled placeholder"
    assert "<script src=" not in src, "blacklight/index.html references an external script"
    assert "<link" not in src and "@import" not in src and "url(" not in src, \
        "blacklight/index.html loads an external stylesheet, font or image"
    urls = set(re.findall(r"https?://[^\s'\"<>)]*", src))
    assert urls <= LINKS_ALLOWED, f"unexpected URL in blacklight/index.html: {sorted(urls - LINKS_ALLOWED)}"
    assert "sessionStorage" not in src and "indexedDB" not in src and "document.cookie" not in src, \
        "blacklight/index.html uses a store other than the one section 17.2 allows"
    uses = re.findall(r"localStorage\s*(.{0,28})", src)
    if persist:
        allowed = (f".getItem('{STORE_KEY}'", f".setItem('{STORE_KEY}'")
        assert len(uses) == 2 and all(u.startswith(allowed) for u in uses), \
            f"localStorage may only read and write '{STORE_KEY}', found: {uses}"
    else:
        assert not uses, "PERSIST_NOTEBOOK is off but the page still uses localStorage"
    assert not re.search(r'"(lat|lng|latitude|longitude)"\s*:', src), \
        "blacklight/index.html carries a coordinate field"

    assert page.count("url(data:font/woff2;base64,") == len(FACES) == page.count("url("), \
        "blacklight/index.html has a url() that is not an inlined font"
    assert page.startswith("<!DOCTYPE html>") and page.rstrip().endswith("</html>"), \
        "blacklight/index.html is not a complete document"
    assert '<meta charset="utf-8">' in page and 'name="viewport"' in page
    return page, counts


def main():
    page, c = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(page)
    print(f"{'blacklight/index.html':34s} {OUT.stat().st_size // 1024:5d} KB   "
          f"fonts={len(FACES)} inlined")
    print(f"\nblacklight night: {c['taxa']} taxa, {c['records']} records, "
          f"{c['orders']} orders, {c['families']} families"
          + (f", {c['undated']} undated records left out" if c["undated"] else ""))
    print("records reconcile; no coordinates, no external requests; notebook: "
          + (f"localStorage key '{STORE_KEY}' (exception PENDING, BUILD_SPEC 17.2)"
             if PERSIST_NOTEBOOK else "in memory only, no web storage"))


if __name__ == "__main__":
    main()
