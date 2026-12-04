#!/usr/bin/env python3
"""Find the S68v52 counterpart of an EL71v45 data structure field (e.g. a RECT in a GUI descriptor).

  dmatch.py ADDR[:LEN] ... [--scan-rects] [--quiet]

Both images are normalized with pointer-looking aligned words (top byte 0xA0..0xAF) zeroed.
The LEN bytes at ADDR (default 8, a RECT) are skipped; the bytes before and after are matched
with the same seed-and-extend as xmatch.py. Prints the S68 bytes at the matching place.

--scan-rects: find every RECT-like value in EL71 (see rects()) and print a TSV
    el71_addr el71_rect s68_addr s68_rect context_before/after margin
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xmatch import ROOT, BASE, Index  # noqa: E402

MAX_EXT = 256  # bytes


def normalized_data(path):
    cache = os.path.join(ROOT, 'tmp', os.path.basename(path) + '.dnorm')
    if os.path.exists(cache) and os.path.getmtime(cache) > os.path.getmtime(path):
        return open(cache, 'rb').read()
    w = np.frombuffer(open(path, 'rb').read(), dtype='<u4').copy()
    top = w >> 24
    w[(top >= 0xA0) & (top <= 0xAF)] = 0
    data = w.tobytes()
    open(cache, 'wb').write(data)
    return data


def ext(nref, ntgt, ro, to, step):
    n = 0
    while n < MAX_EXT:
        if step < 0:
            ro, to = ro - 1, to - 1
            if ro < 0 or to < 0:
                break
        if ro >= len(nref) or to >= len(ntgt) or nref[ro] != ntgt[to]:
            break
        if step > 0:
            ro, to = ro + 1, to + 1
        n += 1
    return n


def dmatch(nref, ntgt, idx, o, ln):
    scores = {}
    seeds = [o - 8, o - 12, o - 16, o + ln, o + ln + 4, o + ln + 8]
    for s in seeds:
        if s < 0:
            continue
        hits = idx.lookup(nref[s:s + 8])
        if hits is None:
            continue
        for p in hits:
            t = int(p) - (s - o)
            if t in scores or t < 0 or (t - o) % 2:
                continue
            b = ext(nref, ntgt, o, t, -1)
            f = ext(nref, ntgt, o + ln, t + ln, 1)
            scores[t] = (b, f)
    if not scores:
        return None
    ranked = sorted(scores.items(), key=lambda kv: kv[1][0] + kv[1][1], reverse=True)
    t, (b, f) = ranked[0]
    second = sum(ranked[1][1]) if len(ranked) > 1 else 0
    if b + f < 12 or b + f <= second:
        return None
    return t, b, f, b + f - second


def rects(d, W=240, H=320, lo=0, hi=0x1400000):
    """RECT-like 4 x int16 at even offsets touching a screen edge or a common UI boundary."""
    a = np.frombuffer(d[lo:hi], dtype='<u2')
    x0, y0, x1, y1 = a[:-3], a[1:-2], a[2:-1], a[3:]
    ok = (x0 < x1) & (x1 <= W - 1) & (y0 < y1) & (y1 <= H - 1)
    edge = (x1 == W - 1) | (y1 == H - 1) | (x1 == W - 2) | (x1 == W - 3) | (x1 == W - 4) | (x1 == W - 5)
    return [lo + 2 * int(i) for i in np.nonzero(ok & edge)[0]]


def r4(d, o):
    return tuple(int.from_bytes(d[o + i:o + i + 2], 'little') for i in range(0, 8, 2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('addrs', nargs='*')
    ap.add_argument('--scan-rects', action='store_true')
    a = ap.parse_args()
    ref = open(os.path.join(ROOT, 'EL71v45.bin'), 'rb').read()
    tgt = open(os.path.join(ROOT, 'S68v52.bin'), 'rb').read()
    nref = normalized_data(os.path.join(ROOT, 'EL71v45.bin'))
    ntgt = normalized_data(os.path.join(ROOT, 'S68v52.bin'))
    idx = Index(ntgt)
    if a.scan_rects:
        cands = rects(ref)
        print(f'# {len(cands)} rect candidates', file=sys.stderr)
        for o in cands:
            m = dmatch(nref, ntgt, idx, o, 8)
            if m is None:
                print(f'{BASE + o:08X}\t{r4(ref, o)}\t-\t-\t-\t-', flush=True)
            else:
                t, b, f, margin = m
                print(f'{BASE + o:08X}\t{r4(ref, o)}\t{BASE + t:08X}\t{r4(tgt, t)}\t{b}/{f}\t{margin}', flush=True)
        return
    for s in a.addrs:
        addr, _, ln = s.partition(':')
        addr, ln = int(addr, 16), int(ln or '8')
        o = addr - BASE if addr >= BASE else addr
        m = dmatch(nref, ntgt, idx, o, ln)
        if m is None:
            print(f'== {BASE + o:08X}: no unique match')
            continue
        t, b, f, margin = m
        print(f'== {BASE + o:08X} {ref[o:o + ln].hex()} -> {BASE + t:08X} {tgt[t:t + ln].hex()} '
              f'(context -{b}/+{f}, margin {margin})')
        if ln == 8:
            print(f'   {r4(ref, o)} -> {r4(tgt, t)}')


if __name__ == '__main__':
    main()
