# V139: the characters in the string values of the Rudy Map Taiwan archive's label layers, for rudymap/glyphs/charset.txt.
# Reads our own copy (https://shainyhsu.github.io/rudymap/MOI_OSM_Taiwan_TOPO_Rudy.pmtiles), never rudymap.tw. Needs pmtiles.
#   python3 glyph_chars.py MOI_OSM_Taiwan_TOPO_Rudy.pmtiles chars.txt
import gzip, sys, json
from multiprocessing import Pool
from pmtiles.reader import Reader, MmapSource, all_tiles
LAYERS = {b'place', b'ele_point', b'waterway', b'transportation', b'hiking_route', b'route_label', b'poi', b'line_feature', b'landcover', b'boundary', b'cycle_route'}
def varint(b, i):
    r = s = 0
    while True:
        c = b[i]; i += 1; r |= (c & 127) << s; s += 7
        if c < 128: return r, i
def fields(b):
    i = 0; n = len(b)
    while i < n:
        k, i = varint(b, i); f, t = k >> 3, k & 7
        if t == 0: v, i = varint(b, i)
        elif t == 2: l, i = varint(b, i); v = b[i:i + l]; i += l
        elif t == 1: v = b[i:i + 8]; i += 8
        elif t == 5: v = b[i:i + 4]; i += 4
        else: raise ValueError(t)
        yield f, t, v
def chars(data):
    out = set(); b = gzip.decompress(data)
    for f, t, v in fields(b):
        if f != 3: continue
        name = None; vals = []
        for g, u, w in fields(v):
            if g == 1: name = bytes(w)
            elif g == 4:
                for h, x, y in fields(w):
                    if h == 1: vals.append(bytes(y).decode('utf-8', 'replace'))
        if name in LAYERS:
            for s in vals: out.update(s)
    return out
def work(args):
    return chars(args)
if __name__ == '__main__':
    f = open(sys.argv[1], 'rb'); r = Reader(MmapSource(f)); tot = set(); n = 0
    def gen():
        for zxy, data in all_tiles(r.get_bytes): yield data
    with Pool(8) as p:
        for s in p.imap_unordered(work, gen(), chunksize=64): tot |= s; n += 1
    print(n, 'tiles', len(tot), 'chars', file=sys.stderr)
    open(sys.argv[2], 'w', encoding='utf-8').write(''.join(sorted(tot)))
