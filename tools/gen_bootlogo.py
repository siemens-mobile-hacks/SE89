#!/usr/bin/env python3
"""Generate patches/25_boot_logo.vkp: the SE89 switch-on logo.

  gen_bootlogo.py [--source FILE] [--s68]

EL71 draws its switch-on logo (A04BD358) from the descriptor at A081B7D8 {w, h, colours, data,
palette}: an 8-bit image, index 0 and indexes >= colours transparent, on a screen filled with
palette[0], centred. Its logo is 220x27, and the function skips a logo that is not smaller than the
screen, so on 132x176 the screen stayed black.

Default: icons/boot-source.webp (RGBA) on a white background, scaled to SIZE x SIZE and quantized to
255 colours plus the white background (colour 0). That does not fit in the EL71 logo data (5940
bytes, 16 colours), so the image and its palette go to free flash at FREE and the descriptor points
there (see doc/free_space.md).
--s68: the S68 "SIEMENS mobile" logo (S68 A03C6E40) cropped and quantized to 16 colours in the place
of the EL71 data and palette, as before.
"""
import argparse
import os
import struct

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EL71_DESC = 0xA081B7D8
S68_DESC = 0xA03C6E40
COLOURS = 16
FREE = 0xA1300000  # image data, then the palette
SIZE = 128  # the logo must be smaller than the 132x176 screen


def rd(d, a, n):
    return d[a - 0xA0000000:a - 0xA0000000 + n]


def rgb(c):
    r, g, b = c >> 11, (c >> 5) & 63, c & 31
    return (r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2)


def s68_logo():
    s = open(os.path.join(ROOT, 'S68v52_en.bin'), 'rb').read()
    w, h, n, data, pal = struct.unpack('<5I', rd(s, S68_DESC, 20))
    pal = [rgb(c) for c in struct.unpack(f'<{n}H', rd(s, pal, 2 * n))]
    idx = np.frombuffer(rd(s, data, w * h), np.uint8).reshape(h, w)
    img = np.array([pal[i] if i < n else pal[0] for i in idx.flat], np.uint8).reshape(h, w, 3)
    return Image.fromarray(img), pal[0]


def source_logo(path):
    src = Image.open(path).convert('RGBA')
    white = Image.new('RGBA', src.size, (255, 255, 255, 255))
    img = Image.alpha_composite(white, src).convert('RGB').resize((SIZE, SIZE), Image.LANCZOS)
    q = img.quantize(255, dither=Image.Dither.FLOYDSTEINBERG)
    qpal = q.getpalette()[:3 * 255]
    pal = [(255, 255, 255)] + [tuple(qpal[i:i + 3]) for i in range(0, len(qpal), 3)]
    qi = np.array(q).astype(np.uint8) + 1
    qi[(np.array(img).astype(int) >= 248).all(2)] = 0
    return qi, pal


def s68_quantized():
    img, bg = s68_logo()
    arr = np.array(img)
    ys, xs = np.nonzero((arr != bg).any(2))
    img = img.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    q = img.quantize(COLOURS - 1, dither=Image.Dither.NONE)
    qpal = q.getpalette()[:3 * (COLOURS - 1)]
    pal = [bg] + [tuple(qpal[i:i + 3]) for i in range(0, len(qpal), 3)]
    qi = np.array(q).astype(np.uint8) + 1
    qi[np.abs(np.array(img).astype(int) - bg).sum(2) < 24] = 0
    return qi, pal


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--source', default=os.path.join(ROOT, 'icons', 'boot-source.webp'))
    ap.add_argument('--s68', action='store_true', help='the S68 "SIEMENS mobile" logo instead')
    a = ap.parse_args()
    qi, pal = s68_quantized() if a.s68 else source_logo(a.source)
    h, w = qi.shape

    e = open(os.path.join(ROOT, 'SE89_initial.bin'), 'rb').read()
    ow, oh, on, odata, opal = struct.unpack('<5I', rd(e, EL71_DESC, 20))
    data = qi.tobytes()
    pal565 = b''.join(struct.pack('<H', (r >> 3) << 11 | (g >> 2) << 5 | b >> 3) for r, g, b in pal)
    lines = []

    def patch(addr, new, what):
        old = rd(e, addr, len(new))
        for i in range(0, len(new), 16):
            o, n = old[i:i + 16], new[i:i + 16]
            if o != n:
                lines.append(f'{addr - 0xA0000000 + i:07X}: {o.hex().upper()} {n.hex().upper()}')
        lines.append(f';{what}')

    if a.s68:
        if w * h > ow * oh or on < COLOURS:
            raise SystemExit(f'{w}x{h} does not fit in {ow}x{oh}')
        pal565 += rd(e, opal, 2 * on)[len(pal565):]
        title = 'S68 "SIEMENS mobile"'
        patch(EL71_DESC, struct.pack('<2I', w, h), f'size {ow}x{oh} -> {w}x{h}')
        patch(odata, data, 'image data, 8 bit, index 0 transparent')
        patch(opal, pal565, 'palette, colour 0 = background')
    else:
        dpos, ppos = FREE, FREE + len(data)
        if rd(e, FREE, len(data) + len(pal565)) != b'\xFF' * (len(data) + len(pal565)):
            raise SystemExit(f'{FREE:08X} is not free')
        title = os.path.basename(a.source)
        patch(EL71_DESC, struct.pack('<5I', w, h, len(pal), dpos, ppos),
              f'descriptor {ow}x{oh}, {on} colours, data {odata:08X}, palette {opal:08X} -> {w}x{h}, '
              f'{len(pal)} colours, data {dpos:08X}, palette {ppos:08X}')
        patch(dpos, data, f'image data in free flash, {dpos:08X}..{dpos + len(data) - 1:08X}, 8 bit, index 0 = background')
        patch(ppos, pal565, f'palette in free flash, {ppos:08X}..{ppos + len(pal565) - 1:08X}, RGB565, colour 0 = white background')
    path = os.path.join(ROOT, 'patches', '25_boot_logo.vkp')
    out = [';EL71v45', f';SE89: switch-on logo for 132x176 ({title}, descriptor A081B7D8)',
           ';Generated by tools/gen_bootlogo.py, do not edit by hand', ''] + lines + ['']
    open(path, 'wb').write('\r\n'.join(out).encode('cp1251'))
    preview = np.array([pal[i] for i in qi.flat], np.uint8).reshape(h, w, 3)
    Image.fromarray(preview).save(os.path.join(ROOT, 'tmp', 'bootlogo_preview.png'))
    print(f'wrote {os.path.relpath(path, ROOT)}: {w}x{h}, {len(pal)} colours')


if __name__ == '__main__':
    main()
