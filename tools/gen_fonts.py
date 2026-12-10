#!/usr/bin/env python3
"""Generate patches/30_fonts_s68.vkp: S68v52 fonts in the EL71 language pack font format (Phase 2B).

  gen_fonts.py [--preview out.png] [--out patches/30_fonts_s68.vkp]

EL71 font entry (24 bytes, table in the language pack): glyph array, u32 height, u16 index table,
512 page ranges {u8 first, u8 last, u16 start}, fallback char, fallback font. Glyph array entry
(8 bytes): {u8 bytes per row, u8 pixel width, u16 0, u32 bitmap - bitmap base}. Bitmap: {advance,
pixel width, rows, signed x offset, bottom margin}, then rows of 1 bpp, MSB first.

Characters the S68 font lacks are taken from the EL71 font, scaled down to the S68 height; they are
read from EL71v45.bin, so overwriting the EL71 fonts in the patch does not affect them.
The bitmaps and tables are written over the EL71 font data (A19348C4..A19F6F50), around the font
table, which stays where it is. The rest of the old font data is erased to FF by the fonts section of
the optional patches/90_optional_erase_free_space.vkp (tools/optional_erase.py).
See doc/patches/30_fonts_s68.md and doc/free_space.md.
"""
import argparse
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fonts import EL71_LANGPACK, Flash, el71_font_area, el71_fonts, s68_fonts  # noqa: E402
import optional_erase  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# EL71 font id -> S68 font id (0-3 large, 4-7 medium; EL71 8-11 small -> S68 small 11/12)
FONT_MAP = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7, 8: 11, 9: 12, 10: 11, 11: 12}
FALLBACK = 0xB7
ERASE_WIDTH = 1024  # bytes per erase record; sieflasher has no line length limit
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


class Region:
    """Sequential allocator over [start, end) that steps over the reserved ranges."""

    def __init__(self, start, end, reserved):
        self.pos, self.end, self.reserved = start, end, reserved
        self.data = {}

    def put(self, data, align=1):
        while True:
            self.pos += -self.pos % align
            hit = [r for r in self.reserved if self.pos < r[1] and self.pos + len(data) > r[0]]
            if not hit:
                break
            self.pos = hit[0][1]
        if self.pos + len(data) > self.end:
            raise SystemExit(f'fonts do not fit below {self.end:08X}')
        a = self.pos
        self.data[a] = bytearray(data)
        self.pos += len(data)
        return a


def layout(fonts, region, bmp_base):
    """fonts: {eid: (h, glyphs, key)} -> {eid: (glyph_array, idx_table, ranges)}, data put in region.

    The blitter gets a glyph's font height from its bitmap address (A0A3C0AC: the last font whose
    glyph 0 bitmap, bitmap base + offset, lies below the address), so each font's bitmaps are one
    run, in font order, and glyph 0 is an unused empty glyph at the start of the run. Offsets are u32
    and wrap, so bitmaps may lie below the base. The bitmaps go first, the tables after them.
    """
    tables = {}
    for eid, (h, glyphs, key) in fonts.items():
        if key in tables:
            continue
        chars = sorted(glyphs)
        entries = [bytes([0, 0, 0, 0, 0])] + [glyphs[c] for c in chars]
        pos = {}
        garr = bytearray()
        for g in entries:
            if g not in pos:
                pos[g] = region.put(g)
            garr += struct.pack('<BBHI', (g[1] + 7) // 8, g[1], 0, (pos[g] - bmp_base) & 0xFFFFFFFF)
        tables[key] = (chars, garr)
    for key, (chars, garr) in tables.items():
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
        ranges_a = region.put(ranges, 4)
        idx_a = region.put(b''.join(struct.pack('<H', i) for i in idx), 2)
        garr_a = region.put(garr, 4)
        tables[key] = (garr_a, idx_a, ranges_a)
    return {eid: tables[key] for eid, (h, glyphs, key) in fonts.items()}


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


def vkp_lines(base, start, new, width=32, skip=None):
    """Lines for the chunks of new (at start) that differ from base; chunks are cut at skip = (a, b), which
    another record writes (the font table)."""
    o = start - 0xA0000000
    lines = []
    for i in range(0, len(new), width):
        parts = [(i, min(i + width, len(new)))]
        if skip:
            s0, s1 = skip[0] - start, skip[1] - start
            parts = [(max(a, b0), min(b, b1)) for a, b in parts for b0, b1 in ((a, s0), (s1, b))]
            parts = [(a, b) for a, b in parts if a < b]
        for a, b in parts:
            chunk = new[a:b]
            old = base[o + a:o + b]
            if old != chunk:
                lines.append(f'{o + a:07X}: {old.hex().upper()} {chunk.hex().upper()}')
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--preview')
    ap.add_argument('--out', default=os.path.join(ROOT, 'patches', '30_fonts_s68.vkp'))
    a = ap.parse_args()
    el, s6 = Flash(os.path.join(ROOT, 'EL71v45.bin')), Flash(os.path.join(ROOT, 'S68v52_en.bin'))
    E, S = el71_fonts(el), s68_fonts(s6)
    start, end = el71_font_area(el)
    if (start, end) != (0xA19348C4, 0xA19F6F4E):
        raise SystemExit(f'unexpected EL71 font area {start:08X}..{end:08X}')
    end = (end + 3) & ~3  # with the zero padding after the last bitmap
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
    table = el.u32(EL71_LANGPACK + 0x1C)
    hole = (table, table + 24 * el.u32(EL71_LANGPACK + 0x24))
    region = Region(start, end, [hole])
    tables = layout(fonts, region, bmp_base)
    used = region.pos
    image = bytearray(b'\xFF' * (end - start))
    image[hole[0] - start:hole[1] - start] = el.bytes(hole[0], hole[1] - hole[0])
    for addr, data in region.data.items():
        image[addr - start:addr - start + len(data)] = data
    padding = used - start - (hole[1] - hole[0]) - sum(len(d) for d in region.data.values())
    print(f'fonts at {start:08X}..{used:08X} ({used - start} bytes: font table {hole[0]:08X}..{hole[1]:08X}, '
          f'{padding} bytes of padding)')
    print(f'to erase to FF (optional patch): {used:08X}..{end:08X} ({end - used} bytes)')
    base = open(os.path.join(ROOT, 'SE89_initial.bin'), 'rb').read()
    lines = [f';S68v52 fonts in EL71 format over the EL71 fonts at {start:08X}..{used:08X} (font table',
             f';{hole[0]:08X}..{hole[1]:08X} stays); the rest, {used:08X}..{end:08X}, is unused (erased by the optional',
             ';90_optional_erase_free_space.vkp)', '']
    lines += vkp_lines(base, start, image[:used - start], skip=hole)
    lines += ['', ';EL71 font entries -> S68 fonts (glyph array, height, index table, ranges, fallback char)']
    for eid in range(12):
        e = table + 24 * eid
        old = el.bytes(e, 20)
        garr_a, idx_a, ranges_a = tables[eid][:3]
        new = struct.pack('<IIIII', garr_a, fonts[eid][0], idx_a, ranges_a,
                          (struct.unpack_from('<I', old, 16)[0] & 0xFFFF0000) | FALLBACK)
        lines.append(f'{e - 0xA0000000:07X}: {old.hex().upper()} {new.hex().upper()} ; font {eid} -> S68 font '
                     f'{FONT_MAP[eid]}')
    path = a.out
    text = [';EL71v45', ';SE89: S68v52 fonts (132x176) instead of the EL71 240x320 fonts',
            ';Generated by tools/gen_fonts.py, do not edit by hand', ''] + lines + ['']
    open(path, 'wb').write('\r\n'.join(text).encode('cp1251'))
    print(f'wrote {os.path.relpath(path, ROOT)}')
    if os.path.abspath(path) == os.path.join(ROOT, 'patches', '30_fonts_s68.vkp'):
        optional_erase.write_section('fonts', [f';old EL71 font data -> FF, {used:08X}..{end:08X}']
                                     + vkp_lines(base, used, image[used - start:], ERASE_WIDTH))


if __name__ == '__main__':
    main()
