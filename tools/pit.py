#!/usr/bin/env python3
"""Picture tables (PIT) of EL71v45 and of 132x176 SGOLD firmwares, and an EL71 -> other picture mapping.

  pit.py map [--fw s68v52|s75v40] [--out tmp/pitmap.json] [--sheet tmp/pitmap.png] [--rows 0:200]

EL71v45: RESOURCE module at A1B00000, table getter A1B00080; 12-byte entries {s16 w, s16 h,
u32 type, u32 data}. S68v52 and S75v40: 8-byte entries {u8 w, u8 h, u8 type, u8 0, u32 data}
(S68v52 at A19417EC, S75v40 at A19A17EC, see /workspace/sie-pit-extract).
Both use the same type codes and compression (see /workspace/sie-pit-extract/README.md): bit 7 =
compressed, low bits 1 = mono, 5 = RGB332, 8 = RGB565, 0xA = ARGB8888.

The two tables come from the same resource list with pictures added and removed, so they are
aligned in order (dynamic programming) with a similarity score of the pictures shrunk to 12x12.
"""
import argparse
import json
import os
import struct

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EL71_PIT, EL71_PIT_COUNT = 0xA1B01958, 0x6A5
S68_PIT, S68_PIT_COUNT = 0xA19417EC, 1774
# other firmware: (fullflash, PIT address, entry count)
FIRMWARES = {
    's68v52': (os.path.join(ROOT, 'S68v52_en.bin'), S68_PIT, S68_PIT_COUNT),
    's75v40': ('/workspace/fullflashes/S75v40lg1.bin', 0xA19A17EC, 1756),
}
BPP = {5: 1, 8: 2, 0xA: 4}


class Flash:
    def __init__(self, path):
        self.d = open(path, 'rb').read()

    def bytes(self, a, n):
        return self.d[a - 0xA0000000:a - 0xA0000000 + n]

    def u32(self, a):
        return struct.unpack_from('<I', self.d, a - 0xA0000000)[0]


def el71_pit(f):
    out = []
    for i in range(EL71_PIT_COUNT):
        w, h, t, p = struct.unpack('<hhII', f.bytes(EL71_PIT + 12 * i, 12))
        out.append((w, h, t, p))
    return out


def sgold_pit(f, addr, count):
    out = []
    for i in range(count):
        w, h, t, z, p = struct.unpack('<BBBBI', f.bytes(addr + 8 * i, 8))
        out.append((w, h, t, p))
    return out


def s68_pit(f):
    return sgold_pit(f, S68_PIT, S68_PIT_COUNT)


def data_size(f, w, h, t, p):
    """Bytes of pixel data in flash."""
    depth = t & 0x7F
    if depth == 1:
        return (w + 7) // 8 * h
    bpp = BPP[depth]
    if not t & 0x80:
        return w * h * bpp
    o, n, want = p - 0xA0000000, 0, w * h
    while n < want:
        c = f.d[o]
        if c < 0x80:
            n += c
            o += 1 + bpp
        else:
            n += 256 - c
            o += 1 + (256 - c) * bpp
    return o - (p - 0xA0000000)


def decode(f, w, h, t, p):
    """-> h x w x 4 uint8 RGBA."""
    depth = t & 0x7F
    if w <= 0 or h <= 0 or not (0xA0000000 <= p < 0xA0000000 + len(f.d)):
        return None
    if depth == 1:
        s = (w + 7) // 8
        raw = np.frombuffer(f.bytes(p, s * h), np.uint8).reshape(h, s)
        bits = np.unpackbits(raw, axis=1)[:, :w]
        img = np.zeros((h, w, 4), np.uint8)
        img[..., 3] = bits * 255
        return img
    if depth not in BPP:
        return None
    bpp = BPP[depth]
    n = data_size(f, w, h, t, p)
    raw = f.bytes(p, n)
    if t & 0x80:
        out, o = bytearray(), 0
        while len(out) < w * h * bpp:
            c = raw[o]
            o += 1
            if c < 0x80:
                out += raw[o:o + bpp] * c
                o += bpp
            else:
                out += raw[o:o + (256 - c) * bpp]
                o += (256 - c) * bpp
        raw = bytes(out)
    px = np.frombuffer(raw, np.uint8)
    img = np.zeros((h, w, 4), np.uint8)
    if depth == 8:
        v = px.view('<u2').reshape(h, w).astype(np.uint32)
        img[..., 0] = (v >> 11) << 3
        img[..., 1] = ((v >> 5) & 0x3F) << 2
        img[..., 2] = (v & 0x1F) << 3
        img[..., 3] = np.where(v == 0xE000, 0, 255)
    elif depth == 5:
        v = px.reshape(h, w).astype(np.uint32)
        img[..., 0] = (v >> 5) * 255 // 7
        img[..., 1] = ((v >> 2) & 7) * 255 // 7
        img[..., 2] = (v & 3) * 255 // 3
        img[..., 3] = np.where(v == 0xC0, 0, 255)
    else:
        v = px.reshape(h, w, 4)
        img[..., 0], img[..., 1], img[..., 2], img[..., 3] = v[..., 2], v[..., 1], v[..., 0], v[..., 3]
    return img


def thumb(img, n=12):
    """Premultiplied RGBA shrunk to n x n (box filter), as a float vector."""
    if img is None:
        return np.zeros(n * n * 4)
    ys, xs = np.nonzero(img[..., 3])
    if len(ys):
        img = img[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = img.shape[:2]
    a = img[..., 3:4].astype(float) / 255
    x = np.concatenate([img[..., :3] * a, a * 255], axis=2)
    ys = (np.arange(h) * n // h)
    xs = (np.arange(w) * n // w)
    out = np.zeros((n, n, 4))
    cnt = np.zeros((n, n, 1))
    np.add.at(out, (ys[:, None], xs[None, :]), x)
    np.add.at(cnt, (ys[:, None], xs[None, :]), 1)
    out = out / np.maximum(cnt, 1)
    return out.reshape(-1) / 255


def similarity(E, S):
    """Matrix of picture similarity in [0, 1]: thumbnail distance and aspect ratio."""
    te = np.array([thumb(i) for i in E['img']])
    ts = np.array([thumb(i) for i in S['img']])
    d2 = (te ** 2).sum(1)[:, None] + (ts ** 2).sum(1)[None, :] - 2 * te @ ts.T
    d = np.sqrt(np.maximum(d2, 0) / te.shape[1])
    sim = np.clip(1 - d * 2.5, 0, 1)
    ae = np.array([np.log(max(w, 1) / max(h, 1)) for w, h, t, p in E['pit']])
    as_ = np.array([np.log(max(w, 1) / max(h, 1)) for w, h, t, p in S['pit']])
    sim *= np.exp(-0.5 * np.abs(ae[:, None] - as_[None, :]))
    te_type = np.array([t & 0x7F for w, h, t, p in E['pit']])
    ts_type = np.array([t & 0x7F for w, h, t, p in S['pit']])
    sim *= np.where((te_type[:, None] == 1) == (ts_type[None, :] == 1), 1, 0.5)
    return sim


def align(sim, gap=0.25):
    """Global alignment maximising sum(sim - gap) over matched pairs."""
    n, m = sim.shape
    score = np.zeros((n + 1, m + 1))
    move = np.zeros((n + 1, m + 1), np.uint8)
    move[1:, 0], move[0, 1:] = 1, 2
    for i in range(1, n + 1):
        diag = score[i - 1, :-1] + sim[i - 1] - gap
        up = score[i - 1, 1:]
        row = np.empty(m + 1)
        row[0] = 0
        mv = np.zeros(m + 1, np.uint8)
        best = np.where(diag >= up, diag, up)
        mv[1:] = np.where(diag >= up, 0, 1)
        for j in range(1, m + 1):
            left = row[j - 1]
            if left > best[j - 1]:
                row[j], mv[j] = left, 2
            else:
                row[j] = best[j - 1]
        score[i], move[i] = row, mv
    pairs = {}
    i, j = n, m
    while i > 0 and j > 0:
        if move[i, j] == 0:
            pairs[i - 1] = j - 1
            i, j = i - 1, j - 1
        elif move[i, j] == 1:
            i -= 1
        else:
            j -= 1
    return pairs


def safe_decode(f, *e):
    try:
        return decode(f, *e)
    except (ValueError, IndexError, KeyError):
        return None


def load(f, pit):
    return {'pit': pit, 'img': [safe_decode(f, *e) for e in pit]}


def sheet(E, S, pairs, sim, path, rows=None):
    """Side-by-side image of EL71 picture / matched picture for visual checking."""
    import subprocess
    rows = rows if rows is not None else sorted(pairs)
    cw, ch = 120, 60
    canvas = np.full((ch * len(rows), cw * 2, 4), 255, np.uint8)
    for r, i in enumerate(rows):
        for k, img in enumerate((E['img'][i], S['img'][pairs[i]] if i in pairs else None)):
            if img is None:
                continue
            h, w = img.shape[:2]
            sc = min(1, (cw - 2) / w, (ch - 2) / h)
            if sc < 1:
                ys = (np.arange(int(h * sc)) / sc).astype(int)
                xs = (np.arange(int(w * sc)) / sc).astype(int)
                img = img[ys][:, xs]
            h, w = img.shape[:2]
            a = img[..., 3:4] / 255
            dst = canvas[r * ch:r * ch + h, k * cw:k * cw + w]
            dst[..., :3] = (img[..., :3] * a + dst[..., :3] * (1 - a)).astype(np.uint8)
    h, w = canvas.shape[:2]
    rgb = canvas[..., :3].tobytes()
    subprocess.run(['convert', '-size', f'{w}x{h}', '-depth', '8', 'rgb:-', path], input=rgb, check=True)


def build_map(fw='s68v52'):
    path, addr, count = FIRMWARES[fw]
    el = Flash(os.path.join(ROOT, 'EL71v45.bin'))
    other = Flash(path)
    E, S = load(el, el71_pit(el)), load(other, sgold_pit(other, addr, count))
    sim = similarity(E, S)
    pairs = align(sim)
    return el, other, E, S, sim, pairs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['map'])
    ap.add_argument('--fw', default='s68v52', choices=FIRMWARES)
    ap.add_argument('--out', default=os.path.join(ROOT, 'tmp', 'pitmap.json'))
    ap.add_argument('--sheet')
    ap.add_argument('--rows', help='EL71 id range for --sheet, e.g. 0:200')
    a = ap.parse_args()
    el, s6, E, S, sim, pairs = build_map(a.fw)
    out = {i: {a.fw: j, 'sim': round(float(sim[i, j]), 3), 'el71': E['pit'][i][:2], 'size': S['pit'][j][:2]}
           for i, j in sorted(pairs.items())}
    json.dump(out, open(a.out, 'w'), indent=0)
    good = sum(1 for v in out.values() if v['sim'] > 0.6)
    print(f'{len(pairs)} of {len(E["pit"])} EL71 pictures paired, {good} with similarity > 0.6')
    if a.sheet:
        rows = None
        if a.rows:
            lo, hi = map(int, a.rows.split(':'))
            rows = list(range(lo, hi))
        sheet(E, S, pairs, sim, a.sheet, rows)


if __name__ == '__main__':
    main()
