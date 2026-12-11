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
meta.lat or meta.lng. tree_data.json is read for one thing only, a record count to
reconcile against.

Usage:
    python3 scripts/build_blacklight.py
"""
import base64
import collections
import datetime
import re
import sys

from build_pages import ROOT, TPL, dump, load

OUT = ROOT / "blacklight" / "index.html"
FONTS = ROOT / "scripts" / "vendor" / "fonts"

# What comes to a sheet. Everything else Roy logs (plants, birds, fungi) stays in the atlas.
KEEP = ("Insecta", "Arachnida")

# APPROVED BY GRAHAM 2026-12-11 - BUILD_SPEC section 17.2. Section 9 says "no web storage" and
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
function writeStore(){ try { localStorage.setItem('%(key)s', JSON.stringify(book)); kept = true; } catch(e) { kept = false; } }
// Entries are taxon id -> a stamp, and `_cleared` is the stamp of the last Clear notebook.
// Stamps start from the clock but do not rely on it moving forward: a new entry is always
// stamped above everything this notebook holds, and a clear at or above every entry. So an
// entry logged after a clear is kept and one logged before it is not, whatever the device
// clock did in between.
function top(o){ let t = 0; for (const k of Object.keys(o)) t = Math.max(t, +o[k] || 0); return t; }
// This tab's copy and the stored one together, minus anything at or before the latest
// clear either knows of. Two tabs add up instead of overwriting each other, and a tab that
// never heard about a clear cannot bring the erased entries back.
function merged(){
  const other = readStore() || {}, cut = Math.max(+other._cleared || 0, +book._cleared || 0), next = {};
  for (const src of [other, book]) for (const k of Object.keys(src)) if (k !== '_cleared' && k !== '__proto__' && +src[k] > cut) next[k] = src[k];
  if (cut) next._cleared = cut;
  return next;
}
function logBook(id){          // true when the entry is new
  book = merged(); if (book[id]) return false;
  book[id] = Math.max(Date.now(), top(book) + 1); writeStore(); return true;
}
function clearBook(){ book = {_cleared: Math.max(Date.now(), top(merged()))}; writeStore(); }
book = readStore() || {};
window.addEventListener('storage', e => { if (e.key === '%(key)s' || e.key === null) { book = readStore() || {}; bookChanged(); } });""" % {"key": STORE_KEY}

STORE_MEMORY = """let book = {};
const kept = false;
function logBook(id){ if (book[id]) return false; book[id] = Object.keys(book).length + 1; return true; }
function clearBook(){ book = {}; }"""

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

# Every link the page's own markup or script may name.
HREFS_ALLOWED = {"../index.html", "#"} | LINKS_ALLOWED

# (pattern, what it means). Matched case-insensitively against the page's code.
DENY = [
    (r"<script\b[^>]*\bsrc\s*=", "references an external script"),
    (r"<(link|img|iframe|video|audio|source|object|embed|picture|base|form)\b|\bsrc\s*=",
     "has an element that loads or sends something"),
    (r"@import|\burl\s*\(", "has a CSS import or url()"),
    (r"\b(fetch|XMLHttpRequest|sendBeacon|WebSocket|EventSource|importScripts)\b|\bimport\s*\(",
     "makes a network call"),
    (r"\b(sessionStorage|indexedDB|cookieStore|caches)\b|document\s*\.\s*cookie",
     "uses a store other than the one section 17.2 allows"),
    (r"\b(lat|lng|lon|latitude|longitude|coords?|geolocation)\b",
     "names a coordinate"),
]

TAXON_KEYS = {"i", "s", "c", "o", "f", "r", "d", "u"}


def obs_id(o):
    return int(o["url"].rsplit("/", 1)[1])


def compose(farm, taxonomy, tree):
    """farm_data + taxonomy -> the payload, and the counts the build prints.
    tree_data.json is read only to reconcile against."""
    by_taxon = collections.defaultdict(list)
    kept = undated = 0
    for o in farm["observations"]:
        if o.get("cls") not in KEEP:
            continue
        kept += 1
        if not o.get("d"):
            undated += 1            # cannot land on a night of the year
            continue
        try:
            datetime.date.fromisoformat(o["d"])
        except ValueError:
            sys.exit(f"ERROR: observation {o.get('url')} has a date that is not a real "
                     f"calendar day: {o['d']!r}. The page would silently never show it.")
        by_taxon[o["tid"]].append(o)

    rows = []
    for tid, obs in by_taxon.items():
        t = taxonomy.get(str(tid))
        if t is None:
            sys.exit(f"ERROR: taxon {tid} is in farm_data.json but not in taxonomy.json. "
                     f"Run scripts/fetch_taxonomy.py (step 1) first.")
        # (date, id), not date alone: 103 taxa have two or more records on one day (at the
        # 2026-11-15 snapshot), and a tie left in input order would make the file depend on
        # the order the API returned.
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
    # Reconcile against a count this script did not make: the tree step 3 built from the
    # same observations, whose own totals build_tree.py asserts. A filter here that drifted
    # from the atlas, or a record dropped or doubled on the way, shows up as a difference.
    in_tree = sum(k["o"] for k in tree["tree"].get("k", []) if k["n"] in KEEP)
    assert records + undated == kept == in_tree, \
        (f"records do not reconcile: {records} in the payload + {undated} undated, {kept} "
         f"kept from farm_data.json, {in_tree} under {' + '.join(KEEP)} in tree_data.json")
    # The two whitelists below are true of the code above as written. They are here for the
    # next edit: adding a field to the payload has to be a decision, not a side effect.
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
    if not FACES:
        return ""
    # The OFL asks that the copyright and licence travel with the fonts. The texts cannot
    # sit in the page, so the page names them and says where they are.
    rules = ["/* Fonts embedded below: Spectral, copyright 2017 The Spectral Project Authors; "
             "Schibsted Grotesk, copyright 2023 The Schibsted-Grotesk Project Authors; "
             "DM Mono, copyright 2020 The DM Mono Project Authors. Each is licensed under the "
             "SIL Open Font License, Version 1.1. The licence texts are the OFL-*.txt files "
             "in scripts/vendor/fonts/ of this site's source repository. */"]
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
    payload, counts = compose(load("farm_data.json"), load("taxonomy.json"),
                              load("tree_data.json"))
    src = (TPL / "tpl_blacklight.html").read_text()

    # dump() escapes "</". This goes further and leaves no "<" in the block at all, because
    # "<!--" followed by "<script" inside a script element also changes how the rest of
    # the page is parsed. \u003c is the same character to JSON.parse.
    tokens = (("/*__BLACKLIGHT__*/", dump(payload).replace("<", "\\u003c")),
              ("/*__NOTEBOOK_STORE__*/", STORE_PERSIST if persist else STORE_MEMORY),
              ("/*__FONTS__*/", font_css()))
    for token, _ in tokens:
        if src.count(token) != 1:
            sys.exit(f"ERROR: tpl_blacklight.html must hold {token} exactly once, "
                     f"found {src.count(token)}")
    page = code = src
    for token, value in tokens:
        page = page.replace(token, value)
        # `code` is what a person wrote: the template plus the store, with the payload and
        # the fonts left out. The text checks run on it. The payload is inert JSON that the
        # page only ever writes as text, and it is checked by structure in compose(), so
        # a common name that happens to contain "http://" cannot fail the build and
        # 150 KB of base64 can neither hide a hit nor fake one.
        code = code.replace(token, value if token == "/*__NOTEBOOK_STORE__*/" else "")

    # The offline-safe convention build_pages.py enforces, plus what this page could get
    # wrong that the atlas cannot. CHECK BEFORE WRITING. This is a deny list of the ways a
    # page loads or sends something, matched whatever the case or spacing. It catches a
    # careless edit; it is not a proof against someone trying to get round it.
    assert "/*__" not in page, "blacklight/index.html has an unfilled placeholder"
    for pattern, what in DENY:
        hit = re.search(pattern, code, re.I)
        assert not hit, f"blacklight/index.html {what}: {hit.group(0)!r}"
    hrefs = set(re.findall(r"""\bhref\s*=\s*["']([^"']*)""", code, re.I))
    assert hrefs <= HREFS_ALLOWED, f"unexpected link in blacklight/index.html: {sorted(hrefs - HREFS_ALLOWED)}"
    urls = set(re.findall(r"(?:https?:)?//[\w-]+(?:\.[\w-]+)+[^\s'\"<>)]*", code, re.I))
    assert urls <= LINKS_ALLOWED, f"unexpected URL in blacklight/index.html: {sorted(urls - LINKS_ALLOWED)}"
    uses = re.findall(r"localStorage\s*(.{0,28})", code)
    if persist:
        allowed = (f".getItem('{STORE_KEY}'", f".setItem('{STORE_KEY}'")
        assert len(uses) == 2 and all(u.startswith(allowed) for u in uses), \
            f"localStorage may only read and write '{STORE_KEY}', found: {uses}"
    else:
        assert not uses, "PERSIST_NOTEBOOK is off but the page still uses localStorage"

    # Counted in the font CSS, not in the whole page: the page holds the data, and a common
    # name with "url(" in it must not fail the build. DENY already keeps url() out of code.
    fonts = dict(tokens)["/*__FONTS__*/"]
    assert fonts.count("url(data:font/woff2;base64,") == len(FACES) == fonts.count("url("), \
        "the inlined font CSS has a url() that is not an inlined font"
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
    print("records reconcile with tree_data.json; no coordinates, no external requests; notebook: "
          + (f"localStorage key '{STORE_KEY}' (approved exception, BUILD_SPEC 17.2)"
             if PERSIST_NOTEBOOK else "in memory only, no web storage"))


if __name__ == "__main__":
    main()
