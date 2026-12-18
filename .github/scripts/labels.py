"""The navigation map's labels (V139): rudymap/style-labels.json from the official Rudy Map PMTiles style.

  python3 labels.py style.json rudymap/style-labels.json

style.json is styles/pmtiles_style/style.json of https://github.com/alpha-rudy/taiwan-topo (the source of the
style in rudymap_pmtiles_style.zip; read from GitHub, not from rudymap.tw). Kept: the official symbol layers
that name places (place), peaks and summit boards with their icons (ele_point), rivers and streams (waterway),
trails and roads (transportation) and trail numbers (route_label). Changed: every text uses the one font this
page hosts (rudymap/glyphs, "Noto Sans TC Medium"); a peak's or summit board's name gets its height on a second
line when the tile has one and the name does not already carry it; zoom bands move into the filter as in rudymap.py (tile_zoom, Dead End 22).
Left out: icons other than peaks, place heights, the map version line. Needs the pmtiles package (as rudymap.py).
"""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rudymap import tile_zoom

FONT = ['Noto Sans TC Medium']
KEEP = {'place', 'ele_point', 'waterway', 'transportation', 'route_label'}


def keep(l):
    lay = l.get('layout', {})
    sl = l.get('source-layer')
    if l['type'] != 'symbol' or sl not in KEEP or lay.get('visibility') == 'none':
        return False
    if 'text-field' in lay:
        tf = json.dumps(lay['text-field'])
        if sl == 'place' and ('"ele"' in tf or 'map_version' in json.dumps(l.get('filter'))):
            return False
        return True
    return sl == 'ele_point' and 'icon-image' in lay   # the peak and summit board marks the names stand on


def main(src, out):
    st = json.load(open(src, encoding='utf-8'))
    ls = []
    for l in st['layers']:
        if not keep(l):
            continue
        l = json.loads(json.dumps(l))
        l.pop('metadata', None)
        lay = l['layout']
        if 'text-font' in lay or 'text-field' in lay:
            lay['text-font'] = FONT
        if l.get('source-layer') == 'ele_point' and json.dumps(lay.get('text-field')) == '["to-string", ["get", "name"]]':
            lay['text-field'] = ['case', ['all', ['has', 'ele'], ['!', ['in', ['to-string', ['get', 'ele']], ['to-string', ['get', 'name']]]]],
                                 ['format', ['to-string', ['get', 'name']], {}, '\n', {}, ['to-string', ['get', 'ele']], {'font-scale': 0.8}],
                                 ['to-string', ['get', 'name']]]
        p = l.setdefault('paint', {})
        if 'text-field' in lay and p.get('text-halo-width', 0) < 1.5:   # outdoor light: a white halo at least 1.5 px wide
            p['text-halo-color'] = 'rgba(255,255,255,0.95)'
            p['text-halo-width'] = 1.5
        tile_zoom(l)
        l['source'] = 'rudy'
        l['id'] = 'lbl-' + l['id']
        ls.append(l)
    json.dump({'version': 8, 'name': (st.get('name') or 'Taiwan TOPO') + ' - labels for the navigation map',
               'layers': ls}, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('kept', len(ls), 'of', len(st['layers']), 'layers;', os.path.getsize(out), 'bytes')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
