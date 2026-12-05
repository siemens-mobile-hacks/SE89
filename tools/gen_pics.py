#!/usr/bin/env python3
"""Generate patches/40_pictures.vkp: pictures for 132x176 (Phase 2B).

  gen_pics.py [--icons s75v40,drawn,el71-scaled] [--preview DIR]

Picture NNNN of the EL71 picture table (PIT) is taken from icons/<set>/NNNN.png, from the first set
in --icons that has it (see tools/icons.py for the sets). A picture no set has is the EL71 picture
scaled like el71-scaled. The new pixel data is written over the EL71 picture data
(A1B07068..A1FEBA46, only pictures live there), packed from its start, which is large enough because
every new picture is smaller, and the PIT entries are pointed at it. No EL71 picture is kept, so the
rest of the area, from the end of the new data to A1FEBA46, is unused; the pictures section of the
optional patches/90_optional_erase_free_space.vkp (tools/optional_erase.py) erases it to FF: one free
block that grows or shrinks with the picture data (the script prints its size). See
doc/patches/40_pictures.md and doc/free_space.md.

Encoding: an EL71 1 bpp picture stays 1 bpp, a 32 bpp ARGB one stays ARGB; the others become 16 bpp
RGB565 (0xE000 transparent), or ARGB if the PNG has alpha other than 0 and 255.
"""
import argparse
import os
import re
import struct
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import icons  # noqa: E402
import optional_erase  # noqa: E402
import pit  # noqa: E402

ROOT = pit.ROOT
AREA = icons.AREA
ERASE_WIDTH = 1024  # bytes per erase record; sieflasher has no line length limit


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


def pick_type(img, typ):
    depth = typ & 0x7F
    if depth in (1, 0xA):
        return typ
    a = img[..., 3]
    return 0x8A if ((a > 0) & (a < 255)).any() else typ


# Feedback dialog icons (1316 error, 1317 warning, 1324.. information, question, ...; 26x87 or 32x85 with the picture in the
# middle 48 rows): the dialog content is as high as the icon, and with 85 rows it scrolled in the
# 58 px content area of the SE89 popup (Stopwatch "Save changes?"). They are cut to FEEDBACK_H rows
# around the picture; the icon box (02_layout_code A0A2FA06) has the same height. 1318..1323 between
# them are hourglass animation frames: cut each around its own picture, the glass jumped between frames.
FEEDBACK = (1316, 1317, *range(1324, 1328))
FEEDBACK_H = 52


def crop_rows(img, h):
    rows = np.nonzero(img[..., 3].max(1))[0]
    if len(rows) == 0 or img.shape[0] <= h:
        return img
    top = max(0, min(img.shape[0] - h, (rows[0] + rows[-1] + 1 - h) // 2))
    return img[top:top + h]


def load_png(path):
    return np.array(Image.open(path).convert('RGBA'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--icons', default='s75v40,drawn,el71-scaled', help='icon sets in icons/, first one wins')
    ap.add_argument('--preview', help='write the new pictures as PNGs here')
    a = ap.parse_args()
    sets = [os.path.join(icons.ICONS, n) for n in a.icons.split(',')]
    for d in sets:
        if not os.path.isdir(d):
            raise SystemExit(f'no icon set {d}')
    el = pit.Flash(os.path.join(ROOT, 'EL71v45.bin'))
    E = pit.el71_pit(el)
    blob = bytearray()
    entries = []
    used = {}
    for i, (w, h, t, p) in enumerate(E):
        if not AREA[0] <= p < AREA[1]:
            entries.append(None)
            continue
        src = next((d for d in sets if os.path.exists(os.path.join(d, f'{i:04d}.png'))), None)
        if src:
            img = load_png(os.path.join(src, f'{i:04d}.png'))
            used[os.path.basename(src)] = used.get(os.path.basename(src), 0) + 1
        else:
            img = pit.safe_decode(el, w, h, t, p)
            if img is None:
                entries.append(None)
                continue
            img = icons.scale(img)
            used['scaled'] = used.get('scaled', 0) + 1
        if i in FEEDBACK:
            img = crop_rows(img, FEEDBACK_H)
        nh, nw = img.shape[:2]
        nt, data = encode(img, pick_type(img, t))
        while len(blob) % 4:
            blob.append(0)
        entries.append((nw, nh, nt, AREA[0] + len(blob)))
        blob += data
        if a.preview:
            os.makedirs(a.preview, exist_ok=True)
            Image.fromarray(img, 'RGBA').save(os.path.join(a.preview, f'{i:04d}.png'))
    end = AREA[0] + len(blob)
    if end > AREA[1]:
        raise SystemExit(f'{len(blob)} bytes do not fit in {AREA[1] - AREA[0]}')
    print(f'{len(blob)} bytes of picture data, pictures from {used}, '
          f'{sum(1 for e in entries if e is None)} pictures kept')
    kept = [i for i, e in enumerate(entries) if e is None and AREA[0] <= E[i][3] < AREA[1]]
    if kept:
        raise SystemExit(f'EL71 pictures {kept} are kept in the area, which is erased after the new data')
    print(f'picture data {AREA[0]:08X}..{end:08X}, to erase to FF (optional patch): {end:08X}..{AREA[1]:08X} ({AREA[1] - end} bytes)')

    base = open(os.path.join(ROOT, 'SE89_initial.bin'), 'rb').read()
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
    text = [';EL71v45', f';SE89: pictures for 132x176 (icon sets {a.icons})', ';Generated by tools/gen_pics.py, do not edit by hand',
            ''] + lines + ['']
    open(path, 'wb').write('\r\n'.join(text).encode('cp1251'))
    print(f'wrote {os.path.relpath(path, ROOT)}')
    erase = [f';old EL71 picture data -> FF, {end:08X}..{AREA[1]:08X}']
    for addr in range(end, AREA[1], ERASE_WIDTH):
        old = base[addr - 0xA0000000:min(addr + ERASE_WIDTH, AREA[1]) - 0xA0000000]
        if old != b'\xFF' * len(old):
            erase.append(f'{addr - 0xA0000000:07X}: {old.hex().upper()} {"FF" * len(old)}')
    optional_erase.write_section('pictures', erase)
    update_docs(end)


def update_docs(end):
    """Write the moving end of the picture data into the docs that give it."""
    e, a0, a1 = end - 0xA0000000, AREA[0] - 0xA0000000, AREA[1] - 0xA0000000
    free = 0x2000000 - e
    H = '[0-9A-F]{7}'
    subs = {
        'doc/patches/40_pictures.md': [
            (rf'\| {a0:07X}\.\.{H} \| new picture data(.*?)\(\d+ bytes\) \|',
             rf'| {a0:07X}..{e - 1:07X} | new picture data\1({e - a0} bytes) |'),
            (rf'\| {H}\.\.{a1 - 1:07X} \| rest of the EL71 picture data, unused;(.*?) \(\d+ bytes\) \|',
             rf'| {e:07X}..{a1 - 1:07X} | rest of the EL71 picture data, unused;\1 ({a1 - e} bytes) |'),
            (rf'{H}\.\.1FFFFFF \([\d.]+ MB, see', f'{e:07X}..1FFFFFF ({free / 2**20:.1f} MB, see'),
        ],
        'doc/free_space.md': [
            (rf'\| {H} \| 1FFFFFF \| \d+ \([\d.]+ MB\) \| {H}\.\.{a1 - 1:07X}: EL71 picture data(.*?), \d+ bytes;',
             rf'| {e:07X} | 1FFFFFF | {free} ({free / 2**20:.2f} MB) | {e:07X}..{a1 - 1:07X}: EL71 picture data\1, '
             rf'{a1 - e} bytes;'),
            (rf'- \*\*{H}\*\*( \([^)]*\))? is where the new pictures end',
             f'- **{e:07X}** is where the new pictures end'),
        ],
    }
    for rel, reps in subs.items():
        path = os.path.join(ROOT, rel)
        s = open(path).read()
        for pat, rep in reps:
            s, n = re.subn(pat, rep, s)
            if n != 1:
                raise SystemExit(f'{rel}: expected one match for {pat!r}, found {n}')
        open(path, 'w').write(s)
    print('updated doc/patches/40_pictures.md, doc/free_space.md')


if __name__ == '__main__':
    main()
