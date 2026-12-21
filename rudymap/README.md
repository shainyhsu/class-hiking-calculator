# 3D base map regions, adapted from Rudy Map

When the whole track lies inside one of these regions (V133 fix 5: or anywhere in Taiwan, see below), the navigation map (導航) draws its own base map, "步程試算 3D 底圖" (Hike Time Estimator 3D base map), adapted from Rudy Map (魯地圖, https://rudymap.tw, by Rudy Chung); outside Taiwan it draws OpenTopoMap. (Until V132 the 3D orbit drew it too; since V133 the orbit is on OpenTopoMap only.) It is not the Rudy Map itself (labels and icons are left out, zoom bands are changed), so it carries its own name, as the Rudy Map licence asks of modified copies. Rudy Chung does not endorse this tool.

- `<id>.pmtiles`: the region's vector tiles from `MOI_OSM_Taiwan_TOPO_Rudy.pmtiles`, copied byte for byte. For each zoom the region's box is widened by `reach_km` in `regions.json`, so the far ground of a tilted view still has a map.
- `style-3d.json`: the layers of the official PMTiles style that lie on the ground (fills, lines, hillshade). Labels and icons are left out: they would need the font files and would sit under the page's own labels. Each layer's zoom band is moved into its filter, so in the tilted view every tile draws the layers of its own zoom, as on a flat map.
- `sprite/`: the official sprite, for the patterned fills.
- `manifest.json`: the source version, each region's boxes, size and SHA-256.
- `LICENSE.txt`: the licences below in full.

## Offline use

"下載離線地圖" (Download offline map), under "離線地圖" at the bottom of the navigation map, stores this page, one region, the 3D style and sprite, the map code and the terrain tiles around the region on the device; `../sw.js` serves them when there is no network.

Outside these regions (V133 fix 5) the map comes from https://shainyhsu.github.io/rudymap/, an unchanged copy of `MOI_OSM_Taiwan_TOPO_Rudy.pmtiles` that the repository shainyhsu/rudymap publishes (HEAD on rudymap.tw every week, one GET per version). The page reads it by byte range. "下載離線地圖" stores only the ranges its map needs around the route: the header, the leaf directories, the metadata and the tiles in the boxes of `reach_km` below around the route's fit box (the track plus 0.02°), in one file on the device; the map reads them from memory, and tiles outside the boxes are empty, as in a region file. The Rudy Map terms for apps do not allow charging for downloading the map, so this download stays free.

## Licences

- Map data (`<id>.pmtiles`): © 2016–2026 Rudy Chung, under the Rudy Map licence (BSD style: use and redistribution, commercial included, if the notice, conditions and disclaimer go with it; modified copies under a different map name; no endorsement). It contains information from OpenStreetMap (© OpenStreetMap contributors, ODbL, https://www.openstreetmap.org/copyright), the MOI 20 m DTM (Government Open Data License, https://data.gov.tw/license) and the other sources Rudy Map credits. Full texts in `LICENSE.txt`.
- Style and sprite (`style-3d.json`, `sprite/`): the official PMTiles style ships with the licence of the Rudy Map Mapsforge theme: symbols/patterns/code based on the Elevate theme by Tobias Kühn (http://www.openandromaps.org/en/legend/elevate-mountain-hike-theme), Creative Commons Attribution-NonCommercial-ShareAlike 3.0 (http://creativecommons.org/licenses/by-nc-sa/3.0/). The changes made here are under the same licence, which does not allow commercial use.
- Rudy Map terms for apps: https://github.com/alpha-rudy/taiwan-topo#readme (free or paid apps, with or without ads; no charge for downloading the map; credit Rudy Map with a link to https://rudymap.tw; download through https://rudymap.tw; name the app in the User-Agent).

## Adding or changing a region

Edit `regions.json` ([west, south, east, north] boxes). The workflow `.github/workflows/rudymap.yml` then downloads the official files through https://rudymap.tw (HEAD first, one GET per file, this tool named in the User-Agent), cuts every region with `.github/scripts/rudymap.py` and commits the results here.

## Navigation map labels and fonts (V139)

- `style-labels.json`: the label layers of the navigation map (places, streams and rivers, peaks with their height, trails, roads and trail numbers). Made from the official Rudy Map PMTiles style, `styles/pmtiles_style/style.json` of https://github.com/alpha-rudy/taiwan-topo at commit 6276e2f, by `.github/scripts/labels.py`; every text uses the one font hosted here. It carries the style's licence (CC BY-NC-SA 3.0, see Licences above).
- `glyphs/Noto Sans TC Medium/`: MapLibre glyph files (0-255.pbf to 65280-65535.pbf, plus the ranges above U+FFFF that hold a character of `charset.txt`) for Noto Sans TC Medium (https://github.com/notofonts/noto-cjk), SIL Open Font License 1.1 (`glyphs/OFL.txt`), limited to the characters in `glyphs/charset.txt` (made by `.github/scripts/glyph_chars.py` from our own copy of the archive, never from rudymap.tw) and built by `.github/scripts/glyphs.py`.
- `sw.js` caches these files (cache glyph-v1) and "下載離線地圖" saves them, so the labels also show offline.
- Regenerate by hand when the official style changes: `python3 .github/scripts/labels.py style.json rudymap/style-labels.json` (and the glyphs when the characters change). On purpose this is not part of the weekly workflow.
