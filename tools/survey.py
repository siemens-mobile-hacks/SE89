#!/usr/bin/env python3
"""Survey EL71v45 Thumb code for screen-geometry constants and look up the S68v52 values.

  survey.py [--imm 0xEF,0xF0,...] [--lit 0x140,...] [--lo 0] [--hi 0x1400000] > tmp/survey.tsv

Columns: el71_addr kind el71_value s68_addr s68_value window
kind: imm (mov/cmp/add/sub #imm8 at the address) or lit (ldr rX,[pc] whose pool word is the value;
the address is the ldr). s68_value '-' = no unique match.
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xmatch import ROOT, BASE, normalized, match, hw, literal  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--imm', default='0xEF,0xF0,0x77,0x78')
    ap.add_argument('--lit', default='0xEF,0xF0,0x11F,0x120,0x13F,0x140')
    ap.add_argument('--lo', default='0')
    ap.add_argument('--hi', default='0x1400000')
    a = ap.parse_args()
    imms = {int(x, 16) for x in a.imm.split(',') if x}
    lits = {int(x, 16) for x in a.lit.split(',') if x}
    lo, hi = int(a.lo, 16), int(a.hi, 16)
    ref = open(os.path.join(ROOT, 'EL71v45.bin'), 'rb').read()
    tgt = open(os.path.join(ROOT, 'S68v52.bin'), 'rb').read()
    nref = normalized(os.path.join(ROOT, 'EL71v45.bin'))
    ntgt = normalized(os.path.join(ROOT, 'S68v52.bin'))
    h = np.frombuffer(ref[lo:hi], dtype='<u2')
    cands = []
    isimm = ((h & 0xE000) == 0x2000) & np.isin(h & 0xFF, list(imms))
    for i in np.nonzero(isimm)[0]:
        cands.append((lo + 2 * int(i), 'imm'))
    for i in np.nonzero((h & 0xF800) == 0x4800)[0]:
        o = lo + 2 * int(i)
        if literal(ref, o) in lits:
            cands.append((o, 'lit'))
    cands.sort()
    print(f'# {len(cands)} candidates', file=sys.stderr)
    for n, (o, kind) in enumerate(cands):
        if n % 200 == 0:
            print(f'# {n}/{len(cands)}', file=sys.stderr)
        m = match(nref, ntgt, o)
        rv = hw(ref, o) & 0xFF if kind == 'imm' else literal(ref, o)
        if m is None:
            print(f'{BASE + o:08X}\t{kind}\t{rv:#x}\t-\t-\t-')
            continue
        b, f, t = m
        tv = hw(tgt, t) & 0xFF if kind == 'imm' else literal(tgt, t)
        print(f'{BASE + o:08X}\t{kind}\t{rv:#x}\t{BASE + t:08X}\t{tv:#x}\t{b}/{f}', flush=True)


if __name__ == '__main__':
    main()
