# Rudy Map regions for the 3D orbit

The 3D orbit draws the official Rudy Map (魯地圖, https://rudymap.tw, by Rudy Chung) when the whole track lies inside one of these regions, and OpenTopoMap elsewhere. The files here are cut from the official downloads, not redrawn:

- `<id>.pmtiles`: the region's vector tiles from `MOI_OSM_Taiwan_TOPO_Rudy.pmtiles`, copied byte for byte. Zooms below `split` cover the region's wide box, so the far ground of a tilted view still has a map; zooms from `split` up cover the core box.
- `style-3d.json`: the layers of the official PMTiles style that lie on the ground (fills, lines, hillshade). Labels and icons are left out: they would need the font files and would sit under the page's own labels. Each layer's zoom band is moved into its filter, so in the tilted view every tile draws the layers of its own zoom, as on a flat map.
- `sprite/`: the official sprite, for the patterned fills.
- `manifest.json`: the source version, each region's boxes, size and SHA-256.

Map data © OpenStreetMap contributors (ODbL); map and style by Rudy Map. The page credits Rudy Map with a link to https://rudymap.tw, as the Rudy Map terms for apps ask: https://github.com/alpha-rudy/taiwan-topo#readme

## Adding or changing a region

Edit `regions.json` ([west, south, east, north] boxes). The workflow `.github/workflows/rudymap.yml` then downloads the official files through https://rudymap.tw (HEAD first, one GET per file, this tool named in the User-Agent), cuts every region with `.github/scripts/rudymap.py` and commits the results here.
