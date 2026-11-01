# Beetlewood Farms North Atlas

An interactive atlas over one person's iNaturalist records for a farm in Griffin, GA, live at
`beetlewood.gfmcloud.com` on Cloudflare Pages, with GitHub Pages as a fallback. The refresh job is
`.github/workflows/refresh.yml`. This repo is public.

- **Source of truth:** read `BUILD_SPEC.md` before writing code. It holds decisions, formulas, the data
  model and hosting.
- **Generated file:** `index.html` is built. Edit `scripts/templates/tpl_atlas.html`, never the output.
- **Pipeline:** `scripts/README.md` documents the steps.
- **Easy to get wrong:** the farm is in Lamar County despite the Griffin address, and the full iNaturalist
  account is not the farm. `BUILD_SPEC.md` section 1 explains both.
- **Not the product:** `wireframe/` and `archive/` are kept for reference only.
- **Default branch:** `master`.
