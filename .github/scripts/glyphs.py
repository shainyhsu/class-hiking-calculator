# V139: the navigation map's font. MapLibre glyph PBFs (SDF, 24 px, buffer 3, radius 8, cutoff 0.25, as fontnik / sdf-glyph-foundry) for one font,
# limited to the characters in charset.txt. Every one of the 256 ranges gets a file (empty when no character), and so
# does every range above U+FFFF that holds a character of charset.txt (V141), so MapLibre never meets a 404 for a range. Needs freetype-py, numpy and scipy.
#   python3 glyphs.py NotoSansTC-Medium.otf "Noto Sans TC Medium" rudymap/glyphs/charset.txt "rudymap/glyphs/Noto Sans TC Medium"
# The font: https://github.com/notofonts/noto-cjk Sans/SubsetOTF/TC/NotoSansTC-Medium.otf (SIL OFL 1.1, rudymap/glyphs/OFL.txt).
# charset.txt: the characters of the labels in the Rudy Map Taiwan archive (glyph_chars.py, read from our own copy on
# shainyhsu.github.io/rudymap), the 5,401 common Big5 characters, ASCII, Latin-1, CJK punctuation and full-width forms.
import sys, os, math, json
import numpy as np, freetype
from scipy.ndimage import distance_transform_edt

SIZE, BUF, RADIUS, CUTOFF, SS = 24, 3, 8, 0.25, 4   # SS: render at 4x and sample the distance field down

def varint(n):
    out = bytearray()
    while True:
        b = n & 127; n >>= 7
        if n: out.append(b | 128)
        else: out.append(b); return bytes(out)
def zz(n): return (n << 1) ^ (n >> 31)
def fld(f, t, v):
    k = varint((f << 3) | t)
    if t == 0: return k + varint(v)
    return k + varint(len(v)) + v

def glyph(face, cp, asc):
    gi = face.get_char_index(cp)
    if not gi: return None
    face.load_glyph(gi, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING)
    g = face.glyph; bm = g.bitmap; adv = int(round(g.advance.x / 64 / SS))
    w, h = bm.width, bm.rows
    if w == 0 or h == 0:
        return fld(1, 0, cp) + fld(3, 0, 0) + fld(4, 0, 0) + fld(5, 0, zz(0)) + fld(6, 0, zz(0 - asc) & 0xffffffff) + fld(7, 0, adv)
    a = np.array(bm.buffer, dtype=np.uint8).reshape(h, bm.pitch)[:, :w].astype(np.float32) / 255.0
    L, T = g.bitmap_left, g.bitmap_top                 # hi-res pixels; T above the baseline
    l24, r24 = math.floor(L / SS), math.ceil((L + w) / SS)
    t24, b24 = math.ceil(T / SS), math.floor((T - h) / SS)
    W, H = r24 - l24, t24 - b24
    pad = (BUF + RADIUS + 2) * SS
    inside = np.zeros((h + 2 * pad, w + 2 * pad), dtype=bool); inside[pad:pad + h, pad:pad + w] = a >= 0.5
    dout = distance_transform_edt(~inside); din = distance_transform_edt(inside)
    sd = (dout - din + np.where(inside, 0.5, -0.5)) / SS   # signed distance in 24 px units, + outside
    xs = (l24 - BUF + np.arange(W + 2 * BUF) + 0.5) * SS - L + pad      # sample columns in the padded hi-res grid
    ys = T - (t24 + BUF - np.arange(H + 2 * BUF) - 0.5) * SS + pad
    xi = np.clip(np.round(xs - 0.5).astype(int), 0, inside.shape[1] - 1); yi = np.clip(np.round(ys - 0.5).astype(int), 0, inside.shape[0] - 1)
    d = sd[np.ix_(yi, xi)]
    v = np.clip(255 - 255 * (d / RADIUS + CUTOFF), 0, 255).astype(np.uint8)
    return (fld(1, 0, cp) + fld(2, 2, v.tobytes()) + fld(3, 0, W) + fld(4, 0, H) + fld(5, 0, zz(l24) & 0xffffffff)
            + fld(6, 0, zz(t24 - asc) & 0xffffffff) + fld(7, 0, adv))

def main(font, name, charset, out):
    face = freetype.Face(font); face.set_char_size(SIZE * SS * 64)
    asc = int(round(face.size.ascender / 64 / SS))
    cs = sorted(set(ord(c) for c in open(charset, encoding='utf-8').read()))
    os.makedirs(out, exist_ok=True); tot = 0; runs = []
    for r in list(range(256)) + sorted(set(c // 256 for c in cs if c > 65535)):   # V141: and every range above U+FFFF that holds a character of charset.txt (MapLibre asked for them, 404)
        a, z = r * 256, r * 256 + 255
        gl = b''.join(fld(3, 2, x) for x in (glyph(face, c, asc) for c in cs if a <= c <= z) if x)
        fs = fld(1, 2, name.encode()) + fld(2, 2, ('%d-%d' % (a, z)).encode()) + gl
        data = fld(1, 2, fs)
        open(os.path.join(out, '%d-%d.pbf' % (a, z)), 'wb').write(data); tot += len(data)
        if gl and runs and runs[-1][1] == r - 1:
            runs[-1][1] = r
        elif gl:
            runs.append([r, r])
    print(name, 'ascender', asc, 'bytes', tot)
    print('ranges with glyphs (GLYPH_RUNS in index.html):', json.dumps(runs))

if __name__ == '__main__':
    main(*sys.argv[1:])
