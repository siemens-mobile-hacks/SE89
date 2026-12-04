#!/usr/bin/env python3
"""Generate patches/30_fonts_s68.vkp: S68v52 fonts in the EL71 language pack font format (Phase 2B).

  gen_fonts.py [--addr 0xA1300000] [--preview out.png]

EL71 font entry (24 bytes, table in the language pack): glyph array, u32 height, u16 index table,
512 page ranges {u8 first, u8 last, u16 start}, fallback char, fallback font. Glyph array entry
(8 bytes): {u8 bytes per row, u8 pixel width, u16 0, u32 bitmap - bitmap base}. Bitmap: {advance,
pixel width, rows, signed x offset, bottom margin}, then rows of 1 bpp, MSB first.

Characters the S68 font lacks are taken from the EL71 font, scaled down to the S68 height.
The tables and bitmaps go to free flash at --addr; the EL71 font entries are pointed at them.
"""
import argparse
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fonts import EL71_LANGPACK, Flash, el71_fonts, s68_fonts  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# EL71 font id -> S68 font id (0-3 large, 4-7 medium; EL71 8-11 small -> S68 small 11/12)
FONT_MAP = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7, 8: 11, 9: 12, 10: 11, 11: 12}
FALLBACK = 0xB7
# EL71 small italic fonts map to the same S68 fonts as 8/9; reuse those, with their larger EL71 supplement
SUPPLEMENT = {10: 8, 11: 9}


def s68_pixels(f, bpr, addr, h):
    w = f.u8(addr)
    rows = [f.bytes(addr + 1 + y * bpr, bpr) for y in range(h)]
    return w, [[1 if r[x // 8] & (0x80 >> (x % 8)) else 0 for x in range(w)] for r in rows]


def el71_pixels(f, addr, h):
    """EL71 glyph -> (advance, full-height pixel rows)."""
    adv, w, rows, xoff, bottom = f.bytes(addr, 5)
    xoff = xoff - 256 if xoff > 127 else xoff
    bpr = (w + 7) // 8
    width = max(adv, xoff + w, 1)
    pix = [[0] * width for _ in range(h)]
    top = h - bottom - rows
    for y in range(rows):
        r = f.bytes(addr + 5 + y * bpr, bpr)
        for x in range(w):
            if r[x // 8] & (0x80 >> (x % 8)) and 0 <= top + y < h and 0 <= xoff + x < width:
                pix[top + y][xoff + x] = 1
    return adv, pix


def scale(adv, pix, h_from, h_to):
    k = h_to / h_from
    w_from = len(pix[0])
    w_to = max(1, round(w_from * k))
    out = []
    for y in range(h_to):
        y0, y1 = int(y / k), max(int(y / k) + 1, int((y + 1) / k))
        row = []
        for x in range(w_to):
            x0, x1 = int(x / k), max(int(x / k) + 1, int((x + 1) / k))
            cells = [pix[yy][xx] for yy in range(y0, min(y1, h_from)) for xx in range(x0, min(x1, w_from))]
            row.append(1 if cells and sum(cells) / len(cells) >= 0.35 else 0)
        out.append(row)
    return max(1, round(adv * k)), out


def encode(adv, pix, h):
    """Full-height pixel rows -> EL71 glyph bitmap (cropped)."""
    ys = [y for y in range(h) if any(pix[y])]
    if not ys:
        return bytes([adv, 0, 0, 0, 0])
    xs = [x for y in ys for x, v in enumerate(pix[y]) if v]
    top, bot, left, right = ys[0], ys[-1], min(xs), max(xs)
    w = right - left + 1
    bpr = (w + 7) // 8
    data = bytearray([adv, w, bot - top + 1, left, h - 1 - bot])
    for y in range(top, bot + 1):
        row = bytearray(bpr)
        for x in range(w):
            if pix[y][left + x]:
                row[x // 8] |= 0x80 >> (x % 8)
        data += row
    return bytes(data)


def build_font(el, s6, E, S, eid, sid):
    h = S[sid]['height']
    glyphs = {}
    for c, (bpr, a) in S[sid]['glyphs'].items():
        adv, pix = s68_pixels(s6, bpr, a, h)
        glyphs[c] = encode(adv, pix, h)
    eh = E[eid]['height']
    scaled = 0
    for c, (bpr, a) in E[eid]['glyphs'].items():
        if c not in glyphs:
            adv, pix = el71_pixels(el, a, eh)
            glyphs[c] = encode(*scale(adv, pix, eh, h), h)
            scaled += 1
    return h, glyphs, scaled


def layout(fonts, addr, bmp_base):
    """fonts: {eid: (h, glyphs, key)} -> (blob, {eid: (glyph_array, idx_table, ranges)}).

    The blitter gets a glyph's font height from its bitmap address (A0A3C0AC: the last font whose
    first glyph bitmap lies below it), so each font's bitmaps are one region, in font order, and
    glyph 0 is an unused empty glyph at the start of the region.
    """
    blob = bytearray()

    def at():
        return addr + len(blob)

    def align(n=4):
        while len(blob) % n:
            blob.append(0xFF)

    tables = {}
    for eid, (h, glyphs, key) in fonts.items():
        if key in tables:
            continue
        chars = sorted(glyphs)
        fb = 1 + chars.index(FALLBACK)
        pages = {}
        for c in chars:
            pages.setdefault(c >> 7, []).append(c & 0x7F)
        idx = []
        ranges = bytearray()
        for p in range(512):
            if p not in pages:
                ranges += struct.pack('<BBH', 0xFF, 0, 0)
                continue
            lo, hi = pages[p][0], pages[p][-1]
            ranges += struct.pack('<BBH', lo, hi, len(idx))
            have = set(pages[p])
            idx += [1 + chars.index((p << 7) | x) if x in have else fb for x in range(lo, hi + 1)]
        align()
        ranges_a = at()
        blob += ranges
        idx_a = at()
        blob += b''.join(struct.pack('<H', i) for i in idx)
        align()
        garr_a = at()
        blob += bytes(8 * (len(chars) + 1))
        tables[key] = (garr_a, idx_a, ranges_a, chars, glyphs)
    for key, (garr_a, idx_a, ranges_a, chars, glyphs) in tables.items():
        bitmaps = {}
        entries = [bytes([0, 0, 0, 0, 0])] + [glyphs[c] for c in chars]
        for i, g in enumerate(entries):
            if g in bitmaps:
                pos = bitmaps[g]
            else:
                pos = bitmaps[g] = at()
                blob += g
            entry = struct.pack('<BBHI', (g[1] + 7) // 8, g[1], 0, (pos - bmp_base) & 0xFFFFFFFF)
            o = garr_a - addr + 8 * i
            blob[o:o + 8] = entry
    return blob, {eid: tables[key][:3] for eid, (h, glyphs, key) in fonts.items()}


def preview(fonts, path, text='Messages Settings 12:45 Options Back Hello! Привет'):
    import subprocess
    rows = []
    for eid, (h, glyphs, key) in fonts.items():
        line = [[] for _ in range(h)]
        for ch in text:
            g = glyphs.get(ord(ch), glyphs[FALLBACK])
            adv, w, n, xoff, bottom = g[:5]
            xoff = xoff - 256 if xoff > 127 else xoff
            cell = [[0] * max(adv, 1) for _ in range(h)]
            bpr = (w + 7) // 8
            for y in range(n):
                for x in range(w):
                    if g[5 + y * bpr + x // 8] & (0x80 >> (x % 8)):
                        yy, xx = h - bottom - n + y, xoff + x
                        if 0 <= yy < h and 0 <= xx < len(cell[0]):
                            cell[yy][xx] = 1
            for y in range(h):
                line[y] += cell[y]
        rows += line + [[0] * len(line[0])]
    width = max(len(r) for r in rows)
    pgm = f'P5 {width} {len(rows)} 255\n'.encode() + bytes(
        0 if (x < len(r) and r[x]) else 255 for r in rows for x in range(width))
    subprocess.run(['convert', 'pgm:-', '-scale', '200%', path], input=pgm, check=True)


def vkp_lines(base, addr, blob, width=32):
    o = addr - 0xA0000000
    old = base[o:o + len(blob)]
    if any(b != 0xFF for b in old):
        raise SystemExit(f'{addr:08X}: target area is not free')
    lines = []
    for i in range(0, len(blob), width):
        chunk = blob[i:i + width]
        lines.append(f'{o + i:07X}: {old[i:i + len(chunk)].hex().upper()} {chunk.hex().upper()}')
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--addr', type=lambda x: int(x, 0), default=0xA1300000)
    ap.add_argument('--preview')
    a = ap.parse_args()
    el, s6 = Flash(os.path.join(ROOT, 'EL71v45.bin')), Flash(os.path.join(ROOT, 'S68v52_en.bin'))
    E, S = el71_fonts(el), s68_fonts(s6)
    fonts = {}
    cache = {}
    for eid, sid in FONT_MAP.items():
        key = (sid, SUPPLEMENT.get(eid, eid))
        if key not in cache:
            h, glyphs, scaled = build_font(el, s6, E, S, key[1], sid)
            cache[key] = (h, glyphs)
            print(f'font {eid}: S68 {sid}, {h} px, {len(glyphs)} glyphs ({scaled} scaled from EL71)')
        fonts[eid] = (*cache[key], key)
    if a.preview:
        preview(fonts, a.preview)
    bmp_base = el.u32(EL71_LANGPACK + 0x20)
    blob, tables = layout(fonts, a.addr, bmp_base)
    print(f'{len(blob)} bytes at {a.addr:08X}..{a.addr + len(blob):08X}')
    base = open(os.path.join(ROOT, 'SE89_initial.bin'), 'rb').read()
    lines = [f';S68v52 fonts, EL71 format, at {a.addr:08X}', ''] + vkp_lines(base, a.addr, blob)
    lines += ['', ';EL71 font entries -> S68 fonts (glyph array, height, index table, ranges, fallback char)']
    table = el.u32(EL71_LANGPACK + 0x1C)
    for eid in range(12):
        e = table + 24 * eid
        old = el.bytes(e, 20)
        garr_a, idx_a, ranges_a = tables[eid][:3]
        new = struct.pack('<IIIII', garr_a, fonts[eid][0], idx_a, ranges_a,
                          (struct.unpack_from('<I', old, 16)[0] & 0xFFFF0000) | FALLBACK)
        lines.append(f'{e - 0xA0000000:07X}: {old.hex().upper()} {new.hex().upper()} ; font {eid} -> S68 font '
                     f'{FONT_MAP[eid]}')
    path = os.path.join(ROOT, 'patches', '30_fonts_s68.vkp')
    text = [';EL71v45', ';SE89: S68v52 fonts (132x176) instead of the EL71 240x320 fonts',
            ';Generated by tools/gen_fonts.py, do not edit by hand', ''] + lines + ['']
    open(path, 'wb').write('\r\n'.join(text).encode('cp1251'))
    print(f'wrote {os.path.relpath(path, ROOT)}')


if __name__ == '__main__':
    main()
