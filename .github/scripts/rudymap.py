#!/usr/bin/env python3
"""Rudy Map (魯地圖) for the 3D orbit: cut regions out of the official files.

  python3 rudymap.py extract MOI_OSM_Taiwan_TOPO_Rudy.pmtiles rudymap/regions.json rudymap
  python3 rudymap.py style rudymap_pmtiles_style.zip rudymap

The official files come from https://rudymap.tw (the workflow .github/workflows/rudymap.yml downloads them).
Tiles are copied byte for byte; nothing is redrawn. A tilted camera asks for coarser tiles the farther the
ground lies, and because the 3D orbit fits each track to the screen, how far each zoom reaches hardly depends
on the track. So each zoom z covers the region's "fit" box (the tracks it serves) widened by reach_km[z], and
the zooms above the highest one listed reuse its reach. The style keeps the official layers that drape onto
the terrain and drops the labels and icons (symbol layers), which would need the fonts and would sit under
the page's own labels.
Needs the pmtiles package (pip install pmtiles==3.8.2).
"""
import datetime, hashlib, json, math, os, sys, zipfile

from pmtiles.reader import MmapSource, Reader
from pmtiles.tile import zxy_to_tileid
from pmtiles.writer import Writer


def tile_range(z, box):
    """Tiles of zoom z over box [west, south, east, north]: x0, x1, y0, y1, all inclusive."""
    n = 2 ** z

    def tx(lon):
        return min(n - 1, max(0, int((lon + 180) / 360 * n)))

    def ty(lat):
        return min(n - 1, max(0, int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)))

    return tx(box[0]), tx(box[2]), ty(box[3]), ty(box[1])


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def e7(v):
    return int(round(v * 1e7))


def widen(box, km):
    """box [west, south, east, north] widened by km on every side (degrees at the box's middle latitude)."""
    lat = math.radians((box[1] + box[3]) / 2)
    dx, dy = km / (111.32 * math.cos(lat)), km / 110.57
    return [round(box[0] - dx, 4), round(box[1] - dy, 4), round(box[2] + dx, 4), round(box[3] + dy, 4)]


def extract(src, regions_path, out):
    cfg = json.load(open(regions_path, encoding='utf-8'))
    reach = {int(k): v for k, v in cfg['reach_km'].items()}
    os.makedirs(out, exist_ok=True)
    with open(src, 'rb') as f:
        rd = Reader(MmapSource(f))
        head, meta = rd.header(), rd.metadata()
        done = []
        for g in cfg['regions']:
            tiles, per, boxes = [], {}, {}
            for z in range(g['minzoom'], g['maxzoom'] + 1):
                box = boxes[z] = widen(g['fit'], reach[z] if z in reach else reach[max(reach)])
                x0, x1, y0, y1 = tile_range(z, box)
                for x in range(x0, x1 + 1):
                    for y in range(y0, y1 + 1):
                        d = rd.get(z, x, y)
                        if d:
                            tiles.append((zxy_to_tileid(z, x, y), d))
                            c = per.setdefault(z, [0, 0])
                            c[0] += 1
                            c[1] += len(d)
            if not tiles:
                sys.exit('no tiles for region ' + g['id'])
            tiles.sort(key=lambda t: t[0])
            path = os.path.join(out, g['id'] + '.pmtiles')
            w, c = boxes[g['minzoom']], g['fit']
            h = dict(head)
            h.update(min_lon_e7=e7(w[0]), min_lat_e7=e7(w[1]), max_lon_e7=e7(w[2]), max_lat_e7=e7(w[3]),
                     center_zoom=g['maxzoom'], center_lon_e7=e7((c[0] + c[2]) / 2), center_lat_e7=e7((c[1] + c[3]) / 2))
            info = {k: g[k] for k in ('id', 'name', 'fit', 'minzoom', 'maxzoom')}
            info['boxes'] = {str(z): b for z, b in boxes.items()}
            m = dict(meta)
            m['x-region'] = info
            with open(path, 'wb') as o:
                wr = Writer(o)
                for tid, d in tiles:
                    wr.write_tile(tid, d)
                wr.finalize(h, m)
            size = os.path.getsize(path)
            done.append(dict(info, file=g['id'] + '.pmtiles', bytes=size, sha256=sha256(path),
                             tiles=len(tiles), perzoom={str(z): v for z, v in sorted(per.items())}))
            print(g['id'], len(tiles), 'tiles', size, 'bytes |', ' '.join('z%d:%d/%dKB' % (z, v[0], v[1] // 1024) for z, v in sorted(per.items())))
    man = {
        'source': {'file': os.path.basename(src), 'bytes': os.path.getsize(src), 'version': meta.get('version'),
                   'attribution': meta.get('attribution'), 'schema': meta.get('taiwan-topo:schema'),
                   'min_zoom': head['min_zoom'], 'max_zoom': head['max_zoom']},
        'built': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'reach_km': cfg['reach_km'],
        'regions': done,
    }
    json.dump(man, open(os.path.join(out, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('source version', man['source']['version'], 'attribution', man['source']['attribution'])


def tile_zoom(l):
    """Move a layer's zoom band into its filter, where ["zoom"] is the tile's zoom.

    The official style draws each zoom from its own band of layers (minzoom/maxzoom). MapLibre builds a tile's
    features with the tile's zoom but hides a layer by the map's zoom, which is the same on a flat map. In a tilted
    view the tiles near the camera are finer and the far ones coarser than the map's zoom, so their bands were
    built but hidden, and the ground near the camera lost its land cover and contours. With the band in the
    filter, every tile draws the band of its own zoom, as on the flat map.
    """
    if l['type'] in ('background', 'hillshade', 'raster'):
        return
    a, b = l.pop('minzoom', None), l.pop('maxzoom', None)
    cond = []
    if a:
        cond.append(['>=', ['zoom'], math.floor(a)])
    if b is not None and b < 24:
        cond.append(['<', ['zoom'], b])
    if cond:
        f = l.get('filter')
        l['filter'] = ['all'] + ([f] if f is not None else []) + cond


def style(zip_path, out):
    zf = zipfile.ZipFile(zip_path)
    names = zf.namelist()
    print('style zip:', len(names), 'files;', ', '.join(n for n in names if not n.endswith('.pbf'))[:600])
    js = [n for n in names if os.path.basename(n) == 'style.json']
    if len(js) != 1:
        sys.exit('style.json not found once in the zip: %r' % js)
    st = json.loads(zf.read(js[0]))
    keep = []
    for l in st['layers']:
        if l['type'] == 'symbol' or l.get('layout', {}).get('visibility') == 'none':
            continue
        l = dict(l)
        l.pop('metadata', None)
        tile_zoom(l)
        if l.get('source') == 'topo':
            l['source'] = 'rudy'
        elif l.get('source') == 'dem':
            l['source'] = 'demHs'
        elif 'source' in l:
            sys.exit('unexpected source %r in layer %s' % (l['source'], l['id']))
        keep.append(l)
    st3 = {'version': 8, 'name': (st.get('name') or 'Taiwan TOPO') + ' — 3D, no labels', 'layers': keep}
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'style-3d.json'), 'w', encoding='utf-8') as o:
        json.dump(st3, o, ensure_ascii=False, separators=(',', ':'))
    sp = [n for n in names if os.path.basename(os.path.dirname(n)) == 'sprite' and os.path.basename(n).startswith('sprite')
          and n.endswith(('.json', '.png'))]
    if not any(n.endswith('sprite.json') for n in sp):
        sys.exit('sprite/sprite.json not in the zip')
    os.makedirs(os.path.join(out, 'sprite'), exist_ok=True)
    for n in sp:
        with open(os.path.join(out, 'sprite', os.path.basename(n)), 'wb') as o:
            o.write(zf.read(n))
    lic = [n for n in names if 'licen' in os.path.basename(n).lower() or 'readme' in os.path.basename(n).lower()]
    print('kept', len(keep), 'of', len(st['layers']), 'layers;', os.path.getsize(os.path.join(out, 'style-3d.json')), 'bytes; sprite', sorted(os.path.basename(n) for n in sp), '; licence/readme files in zip', lic)


if __name__ == '__main__':
    if len(sys.argv) == 5 and sys.argv[1] == 'extract':
        extract(*sys.argv[2:])
    elif len(sys.argv) == 4 and sys.argv[1] == 'style':
        style(*sys.argv[2:])
    else:
        sys.exit(__doc__)
