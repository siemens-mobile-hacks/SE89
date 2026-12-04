#!/usr/bin/env python3
"""List EL71v45 code that builds a 9-bit screen constant (movs rX,#0xFF; adds rX,#k) and what the
matching S68v52 code has instead.

  scan9.py [--all]

For every site the S68 counterpart is found with xmatch around the site, and the S68 instructions
near it are searched for a MOV to the same register. Prints EL71 address, value, S68 address, S68
value. Sites without a confident S68 counterpart are listed only with --all.
"""
import argparse
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xmatch  # noqa: E402

ROOT = xmatch.ROOT
VALUES = {286, 287, 288, 319, 320, 271, 480, 478, 479}


def sites(e):
    for o in range(0, 0x1400000, 2):
        h1, h2 = struct.unpack_from('<HH', e, o)
        if ((h1 & 0xF800) == 0x2000 and (h1 & 0xFF) == 0xFF and (h2 & 0xF800) == 0x3000
                and ((h2 >> 8) & 7) == ((h1 >> 8) & 7)):
            v = 0xFF + (h2 & 0xFF)
            if v in VALUES:
                yield o, (h1 >> 8) & 7, v


def s68_value(s, t, reg):
    """MOV rreg,#imm (+ optional ADD rreg,#imm) near S68 offset t -> value."""
    for d in range(0, 16, 2):
        for p in (t + d, t - d):
            if p < 0:
                continue
            h = struct.unpack_from('<H', s, p)[0]
            if (h & 0xF800) == 0x2000 and ((h >> 8) & 7) == reg:
                v = h & 0xFF
                h2 = struct.unpack_from('<H', s, p + 2)[0]
                if (h2 & 0xF800) == 0x3000 and ((h2 >> 8) & 7) == reg:
                    v += h2 & 0xFF
                elif (h2 & 0xF800) == 0x0000 and (h2 & 7) == reg and ((h2 >> 3) & 7) == reg:
                    v <<= (h2 >> 6) & 31
                return p, v
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--all', action='store_true')
    a = ap.parse_args()
    e = open(os.path.join(ROOT, 'EL71v45.bin'), 'rb').read()
    s = open(os.path.join(ROOT, 'S68v52_en.bin'), 'rb').read()
    ne = xmatch.normalized(os.path.join(ROOT, 'EL71v45.bin'))
    ns = xmatch.normalized(os.path.join(ROOT, 'S68v52_en.bin'))
    for o, reg, v in sites(e):
        t = None
        for d in (-2, -4, 4, 6, -6, 8, -8, 10):
            m = xmatch.match(ne, ns, o + d)
            if m:
                t = m[2] - d
                break
        r = s68_value(s, t, reg) if t is not None else None
        if r:
            print(f'{0xA0000000 + o:08X} r{reg} {v:3d}  S68 {0xA0000000 + r[0]:08X} {r[1]}')
        elif a.all:
            print(f'{0xA0000000 + o:08X} r{reg} {v:3d}  S68 ?')


if __name__ == '__main__':
    main()
