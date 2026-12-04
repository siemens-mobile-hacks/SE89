#!/usr/bin/env python3
"""Align EL71v45 Thumb code with S68v52 and list every differing immediate / literal.

  align.py [--lo HEX] [--hi HEX] > tmp/align.tsv

Walks EL71 from lo to hi; at each position not yet covered it looks up the S68 match
(xmatch.match). A match aligns the whole window, so the walk continues after it.
Output rows (only for aligned halfwords that differ):
  el71_addr  s68_addr  kind  el71_value  s68_value  el71_insn  s68_insn
kind: imm (mov/cmp/add/sub #imm8), lit (ldr [pc] pool word, values < 0x10000), other.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xmatch  # noqa: E402
from xmatch import ROOT, BASE, normalized, hw, literal  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--lo', default='0')
    ap.add_argument('--hi', default='0x1400000')
    a = ap.parse_args()
    lo, hi = int(a.lo, 16), int(a.hi, 16)
    xmatch.MAX_SEED_HITS = 300
    ref = open(os.path.join(ROOT, 'EL71v45.bin'), 'rb').read()
    tgt = open(os.path.join(ROOT, 'S68v52.bin'), 'rb').read()
    nref = normalized(os.path.join(ROOT, 'EL71v45.bin'))
    ntgt = normalized(os.path.join(ROOT, 'S68v52.bin'))
    o = lo
    covered = 0
    last_report = lo
    while o < hi:
        if o - last_report >= 0x40000:
            print(f'# {BASE + o:08X} covered {covered / max(1, o - lo):.0%}', file=sys.stderr, flush=True)
            last_report = o
        if nref[o:o + 8] == b'\0' * 8 or nref[o:o + 8] == b'\xff' * 8:
            o += 8
            continue
        m = xmatch.match(nref, ntgt, o)
        if m is None or m[0] + m[1] < 12:
            o += 8
            continue
        b, f, t = m
        start, tstart = o - 2 * b, t - 2 * b
        end = o + 2 * f + 2
        for ro in range(max(start, lo), end, 2):
            to = tstart + (ro - start)
            rh, th = hw(ref, ro), hw(tgt, to)
            rl, tl = literal(ref, ro), literal(tgt, to)
            if rl is not None:
                if rl != tl and (rl < 0x10000 or tl < 0x10000):
                    print(f'{BASE + ro:08X}\t{BASE + to:08X}\tlit\t{rl:#x}\t{tl:#x}\t{rh:04X}\t{th:04X}')
            elif rh != th and nref[ro:ro + 2] != b'\0\0':
                kind = 'imm' if (rh & 0xE000) == 0x2000 else 'other'
                rv, tv = (rh & 0xFF, th & 0xFF) if kind == 'imm' else (rh, th)
                print(f'{BASE + ro:08X}\t{BASE + to:08X}\t{kind}\t{rv:#x}\t{tv:#x}\t{rh:04X}\t{th:04X}')
        covered += end - max(o, lo)
        o = end
    print(f'# done, covered {covered / max(1, hi - lo):.0%}', file=sys.stderr)


if __name__ == '__main__':
    main()
