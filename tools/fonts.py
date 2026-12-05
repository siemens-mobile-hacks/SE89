#!/usr/bin/env python3
"""Read EL71 (language pack) and S68 (SGOLD) font tables.

Both renderers take the same glyph: one byte pixel width, then height rows of bpr bytes, 1 bpp,
MSB first. Only the lookup tables differ.
"""
import struct

BASE = 0xA0000000


class Flash:
    def __init__(self, path):
        self.d = open(path, 'rb').read()

    def u8(self, a):
        return self.d[a - BASE]

    def u16(self, a):
        return struct.unpack_from('<H', self.d, a - BASE)[0]

    def u32(self, a):
        return struct.unpack_from('<I', self.d, a - BASE)[0]

    def i32(self, a):
        return struct.unpack_from('<i', self.d, a - BASE)[0]

    def bytes(self, a, n):
        return self.d[a - BASE:a - BASE + n]


EL71_LANGPACK = 0xA15C0000   # {0xBBBB, ..., +0x1C fonts_def, +0x20 bitmap base, +0x24 count}
S68_FONTS, S68_FONT_COUNT, S68_MAPS = 0xA0A2D28C, 17, 0xA0A2D358


def el71_fonts(f):
    """font id -> dict(height, fallback_char, fallback_font, glyphs: {char: (bpr, bitmap address)})."""
    bmp_base = f.u32(EL71_LANGPACK + 0x20)
    table, count = f.u32(EL71_LANGPACK + 0x1C), f.u32(EL71_LANGPACK + 0x24)
    fonts = {}
    for i in range(count):
        e = table + 24 * i
        glyphs_a, h, idx_a, ranges_a = f.u32(e), f.u8(e + 4), f.u32(e + 8), f.u32(e + 12)
        glyphs = {}
        for page in range(512):
            r = ranges_a + 4 * page
            first, last, start = f.u8(r), f.u8(r + 1), f.u16(r + 2)
            for lo in range(first, min(last, 0x7F) + 1):
                g = glyphs_a + 8 * f.u16(idx_a + 2 * ((start + lo - first) & 0xFFFF))
                glyphs[page * 128 + lo] = (f.u8(g), (bmp_base + f.u32(g + 4)) & 0xFFFFFFFF)
        fonts[i] = dict(height=h, fallback_char=f.u32(e + 16) & 0xFFFF, fallback_font=f.i32(e + 20),
                        glyphs=glyphs)
    return fonts


def el71_font_area(f):
    """(start, end) of all EL71 font data: page ranges, index tables, glyph arrays, font table, bitmaps."""
    bmp_base = f.u32(EL71_LANGPACK + 0x20)
    table, count = f.u32(EL71_LANGPACK + 0x1C), f.u32(EL71_LANGPACK + 0x24)
    lo, hi = table, table + 24 * count
    for i in range(count):
        e = table + 24 * i
        glyphs_a, idx_a, ranges_a = f.u32(e), f.u32(e + 8), f.u32(e + 12)
        n_idx = 0
        for page in range(512):
            r = ranges_a + 4 * page
            first, last, start = f.u8(r), f.u8(r + 1), f.u16(r + 2)
            if first <= last:
                n_idx = max(n_idx, start + last - first + 1)
        n_glyphs = 1 + max(f.u16(idx_a + 2 * k) for k in range(n_idx))
        lo = min(lo, glyphs_a, idx_a, ranges_a)
        hi = max(hi, glyphs_a + 8 * n_glyphs, idx_a + 2 * n_idx, ranges_a + 4 * 512)
        for k in range(n_glyphs):
            a = (bmp_base + f.u32(glyphs_a + 8 * k + 4)) & 0xFFFFFFFF
            w, rows = f.u8(a + 1), f.u8(a + 2)
            lo, hi = min(lo, a), max(hi, a + 5 + rows * ((w + 7) // 8))
    return lo, hi


def s68_fonts(f):
    fonts = {}
    for i in range(S68_FONT_COUNT):
        e = S68_FONTS + 12 * i
        h, fb, blocks, pages = f.u16(e), f.u16(e + 2), f.u32(e + 4), f.u32(e + 8)
        glyphs = {}
        for page in range(512):
            bi = f.u8(pages + page)
            if bi == 0xFF:
                continue
            b = blocks + 12 * bi
            bpr, bitmap = f.u8(b + 4), f.u32(b + 8)
            first = f.u8(b + 1)
            if first == 0xFF:
                m = f.u32(S68_MAPS + 4 * f.u16(b + 2))
                pairs = [(lo, f.u8(m + lo)) for lo in range(128) if f.u8(m + lo) != 0xFF]
            else:
                last = f.u16(b + 2)
                pairs = [(lo, lo - first) for lo in range(first, min(last, 0x7F) + 1)]
            for lo, k in pairs:
                glyphs[page * 128 + lo] = (bpr, bitmap + k * (bpr * h + 1))
        fonts[i] = dict(height=h, fallback_char=fb, glyphs=glyphs)
    return fonts


def render(f, bpr, addr, h):
    w = f.u8(addr)
    rows = []
    for y in range(h):
        row = f.bytes(addr + 1 + y * bpr, bpr)
        rows.append(''.join('#' if row[x // 8] & (0x80 >> (x % 8)) else '.' for x in range(max(w, 1))))
    return w, rows


if __name__ == '__main__':
    import sys
    el = Flash(sys.argv[1]) if len(sys.argv) > 1 else Flash('EL71v45.bin')
    s6 = Flash(sys.argv[2]) if len(sys.argv) > 2 else Flash('S68v52_en.bin')
    E, S = el71_fonts(el), s68_fonts(s6)
    for name, F, fl in (('EL71', E, el), ('S68', S, s6)):
        for i, fo in F.items():
            print(name, i, 'h', fo['height'], 'glyphs', len(fo['glyphs']), 'fallback', hex(fo['fallback_char']))
    for name, F, fl, i in (('EL71', E, el, 4), ('S68', S, s6, 4)):
        bpr, a = F[i]['glyphs'][ord('A')]
        w, rows = render(fl, bpr, a, F[i]['height'])
        print(name, 'font', i, "'A' width", w, 'bpr', bpr)
        print('\n'.join(rows))
