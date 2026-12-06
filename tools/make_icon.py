"""Generates resources/icons/app.png and app.ico (blue-violet rounded square with a white padlock). Run: python tools/make_icon.py"""
import math, os, struct, zlib
S, SS = 256, 3
def rr(x, y, cx, cy, hx, hy, r):
    qx, qy = abs(x - cx) - hx + r, abs(y - cy) - hy + r
    return math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - r
def glyph(x, y):
    if rr(x, y, .5, .60, .20, .15, .04) <= 0:
        return 2 if (math.hypot(x - .5, y - .58) <= .035 or (abs(x - .5) <= .013 and .58 <= y <= .67)) else 1
    d = math.hypot(x - .5, y - .40)
    if .085 <= d <= .14 and y <= .40: return 1
    if .40 < y <= .46 and .085 <= abs(x - .5) <= .14: return 1
    return 0
def render():
    pix = []
    for j in range(S):
        row = []
        for i in range(S):
            m = g = k = 0
            for a in range(SS):
                for b in range(SS):
                    x, y = (i + (a + .5) / SS) / S, (j + (b + .5) / SS) / S
                    if rr(x, y, .5, .5, .46, .46, .2) <= 0:
                        m += 1; t = glyph(x, y)
                        if t: g += 1; k += (t == 2)
            if not m: row.append((0, 0, 0, 0)); continue
            t = (i + j) / (2 * S); base = (31 + 93 * t, 111 - 19 * t, 235 + 20 * t)
            col = [c + (255 - c) * g / m for c in base]; col = [c + (24 - c) * k / m for c in col]
            row.append((*[int(c) for c in col], int(255 * m / (SS * SS))))
        pix.append(row)
    return pix
def down(pix, f):
    n = len(pix) // f; out = []
    for j in range(n):
        row = []
        for i in range(n):
            px = [pix[j * f + a][i * f + b] for a in range(f) for b in range(f)]; al = sum(p[3] for p in px)
            row.append((0, 0, 0, 0) if not al else (*[sum(p[c] * p[3] for p in px) // al for c in range(3)], al // len(px)))
        out.append(row)
    return out
def png(pix):
    h, w = len(pix), len(pix[0]); raw = b"".join(b"\x00" + bytes(v for p in r for v in p) for r in pix)
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw, 9)) + ch(b"IEND", b"")
def ico(imgs):
    out = struct.pack("<HHH", 0, 1, len(imgs)); off = 6 + 16 * len(imgs); data = b""
    for s, b in imgs: out += struct.pack("<BBBBHHII", s % 256, s % 256, 0, 0, 1, 32, len(b), off + len(data)); data += b
    return out + data
if __name__ == "__main__":
    base = render(); d = os.path.join(os.path.dirname(__file__), "..", "resources", "icons"); os.makedirs(d, exist_ok=True)
    imgs = [(256, png(base))] + [(256 // f, png(down(base, f))) for f in (2, 4, 8, 16)]
    open(os.path.join(d, "app.png"), "wb").write(imgs[0][1]); open(os.path.join(d, "app.ico"), "wb").write(ico(sorted(imgs)))
    print("icons written:", [s for s, _ in imgs])
