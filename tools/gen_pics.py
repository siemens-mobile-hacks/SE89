#!/usr/bin/env python3
"""Generate patches/40_pictures.vkp: EL71 pictures sized for 132x176 (Phase 2B).

  gen_pics.py [--s68 MIN_SIM] [--preview DIR]

Every EL71 picture is scaled by 132/240 (premultiplied Lanczos; 16 px high status icons by 16/24), or, with --s68, replaced by the
S68v52 picture that tools/pit.py pairs with it when the similarity is at least MIN_SIM. The new
pixel data is written over the EL71 picture data (A1B07068..A1FEBA46, only pictures live there),
which is large enough because every new picture is smaller, and the PIT entries are pointed at it.
Pictures keep their type (16 bpp RGB565 with 0xE000 transparent, 32 bpp ARGB, 1 bpp); 8 bpp ones
become 16 bpp.
"""
import argparse
import os
import struct
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pit  # noqa: E402

ROOT = pit.ROOT
SCALE = 132 / 240
# Status icons are 16 px high for the 24 px EL71 icon bar; they keep the icon bar ratio instead.
SCALE_ICONBAR = 16 / 24
AREA = (0xA1B07068, 0xA1FEBA46)


def rle(pixels, bpp):
    """pixels: bytes, bpp bytes each -> PIT compression (c < 0x80: repeat c times, else 256-c literal)."""
    px = [pixels[i:i + bpp] for i in range(0, len(pixels), bpp)]
    out = bytearray()
    i, n = 0, len(px)
    while i < n:
        j = i
        while j + 1 < n and px[j + 1] == px[i] and j - i < 126:
            j += 1
        if j > i:
            out.append(j - i + 1)
            out += px[i]
            i = j + 1
            continue
        k = i
        while k < n and k - i < 128 and not (k + 1 < n and px[k + 1] == px[k]):
            k += 1
        if k == i:
            k = i + 1
        out.append(256 - (k - i))
        for p in px[i:k]:
            out += p
        i = k
    return bytes(out)


def encode(img, typ):
    """RGBA array -> (type, data bytes)."""
    h, w = img.shape[:2]
    depth = typ & 0x7F
    a = img[..., 3]
    if depth == 1:
        bits = (a >= 128).astype(np.uint8)
        pad = (-w) % 8
        bits = np.pad(bits, ((0, 0), (0, pad)))
        return typ, np.packbits(bits, axis=1).tobytes()
    if depth == 0xA:
        bgra = np.stack([img[..., 2], img[..., 1], img[..., 0], a], axis=2).astype(np.uint8).tobytes()
        return (0x8A, rle(bgra, 4)) if typ & 0x80 else (0x0A, bgra)
    r, g, b = (img[..., 0].astype(np.uint16) >> 3, img[..., 1].astype(np.uint16) >> 2,
               img[..., 2].astype(np.uint16) >> 3)
    v = (r << 11) | (g << 5) | b
    v = np.where(v == 0xE000, 0xE020, v)
    v = np.where(a >= 128, v, 0xE000).astype('<u2')
    if depth == 8 and not typ & 0x80:
        return 0x08, v.tobytes()
    return 0x88, rle(v.tobytes(), 2)


def scale(img):
    h, w = img.shape[:2]
    f = SCALE_ICONBAR if h == 16 else SCALE
    nw, nh = max(1, round(w * f)), max(1, round(h * f))
    if (nw, nh) == (w, h):
        return img
    im = Image.fromarray(img, 'RGBA').convert('RGBa').resize((nw, nh), Image.Resampling.LANCZOS)
    return np.array(im.convert('RGBA'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--s68', type=float, help='use the paired S68 picture at or above this similarity')
    ap.add_argument('--preview', help='write the new pictures as PNGs here')
    a = ap.parse_args()
    el = pit.Flash(os.path.join(ROOT, 'EL71v45.bin'))
    E = pit.el71_pit(el)
    pairs, S, s6, sim = {}, None, None, None
    if a.s68 is not None:
        el, s6, Eall, Sall, sim, pairs = pit.build_map()
        S = Sall['pit']
    blob = bytearray()
    entries = []
    used_s68 = 0
    for i, (w, h, t, p) in enumerate(E):
        if not AREA[0] <= p < AREA[1]:
            entries.append(None)
            continue
        j = pairs.get(i)
        if j is not None and sim[i, j] >= a.s68 and S[j][0] <= w and S[j][1] <= h:
            sw, sh, st, sp = S[j]
            data = s6.bytes(sp, pit.data_size(s6, sw, sh, st, sp))
            nw, nh, nt = sw, sh, st
            used_s68 += 1
            img = pit.safe_decode(s6, sw, sh, st, sp)
        else:
            img = pit.safe_decode(el, w, h, t, p)
            if img is None:
                entries.append(None)
                continue
            img = scale(img)
            nh, nw = img.shape[:2]
            nt, data = encode(img, t)
        while len(blob) % 4:
            blob.append(0)
        entries.append((nw, nh, nt, AREA[0] + len(blob)))
        blob += data
        if a.preview and img is not None:
            os.makedirs(a.preview, exist_ok=True)
            Image.fromarray(img, 'RGBA').save(os.path.join(a.preview, f'{i:04d}.png'))
    if AREA[0] + len(blob) > AREA[1]:
        raise SystemExit(f'{len(blob)} bytes do not fit in {AREA[1] - AREA[0]}')
    print(f'{len(blob)} bytes of picture data ({used_s68} from S68), '
          f'{sum(1 for e in entries if e is None)} pictures kept')

    base = open(os.path.join(ROOT, 'ES89_initial.bin'), 'rb').read()
    lines = [f';Picture data, {AREA[0]:08X}..{AREA[0] + len(blob):08X} (over the EL71 picture data)', '']
    o = AREA[0] - 0xA0000000
    for k in range(0, len(blob), 32):
        chunk = blob[k:k + 32]
        lines.append(f'{o + k:07X}: {base[o + k:o + k + len(chunk)].hex().upper()} {chunk.hex().upper()}')
    lines += ['', ';PIT entries {s16 w, s16 h, u32 type, u32 data}']
    for i, e in enumerate(entries):
        if e is None:
            continue
        ea = pit.EL71_PIT + 12 * i - 0xA0000000
        old = base[ea:ea + 12]
        new = struct.pack('<hhII', *e)
        if old != new:
            lines.append(f'{ea:07X}: {old.hex().upper()} {new.hex().upper()} ; {i}: {E[i][0]}x{E[i][1]} -> '
                         f'{e[0]}x{e[1]}')
    path = os.path.join(ROOT, 'patches', '40_pictures.vkp')
    text = [';EL71v45', ';ES89: pictures sized for 132x176', ';Generated by tools/gen_pics.py, do not edit by hand',
            ''] + lines + ['']
    open(path, 'wb').write('\r\n'.join(text).encode('cp1251'))
    print(f'wrote {os.path.relpath(path, ROOT)}')


if __name__ == '__main__':
    main()
