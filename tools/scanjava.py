#!/usr/bin/env python3
"""List romized Java bytecode constants of the EL71 screen size and the S68v52 value at the same code.

  scanjava.py [--values 240,320,...] [--lo A0200000 --hi A0400000]

Every bipush/sipush of one of the values in EL71v45 is looked up in S68v52 by the bytecode around
it (CTX bytes before and after, the constant's operand bytes masked). Prints the EL71 address,
value, and the S68 address and value where the context is unique in S68.
"""
import argparse
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CTX = 4


def consts(d, lo, hi, values):
    for v in values:
        pats = [b'\x11' + v.to_bytes(2, 'big')] + ([b'\x10' + bytes([v])] if v < 128 else [])
        for p in pats:
            for m in re.finditer(re.escape(p), d[lo:hi]):
                yield lo + m.start(), v, len(p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--values', default='240,239,320,319,232,288,130,230,220,200,180,160,120,56,32,24')
    ap.add_argument('--lo', default='A0280000')
    ap.add_argument('--hi', default='A03A0000')
    a = ap.parse_args()
    e = open(os.path.join(ROOT, 'EL71v45.bin'), 'rb').read()
    s = open(os.path.join(ROOT, 'S68v52_en.bin'), 'rb').read()
    lo, hi = int(a.lo, 16) - 0xA0000000, int(a.hi, 16) - 0xA0000000
    values = [int(x) for x in a.values.split(',')]
    for o, v, n in sorted(consts(e, lo, hi, values)):
        before, after = e[o - CTX:o], e[o + n:o + n + CTX]
        rx = re.compile(re.escape(before) + rb'(\x10.|\x11..)' + re.escape(after), re.S)
        hits = [m for m in rx.finditer(s[:0x1000000])]
        if len(hits) != 1:
            continue
        op = hits[0].group(1)
        sv = op[1] if op[0] == 0x10 else int.from_bytes(op[1:], 'big')
        if op[0] == 0x10 and sv > 127:
            sv -= 256
        if sv != v:
            print(f'{0xA0000000 + o:08X} {v:4d}  S68 {0xA0000000 + hits[0].start() + CTX:08X} {sv:4d}')


if __name__ == '__main__':
    main()
