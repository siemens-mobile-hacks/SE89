#!/usr/bin/env python3
"""Find the S68v52 counterpart of EL71v45 Thumb code and show the S68 immediates.

  xmatch.py ADDR [ADDR...] [--quiet] [--ref EL71v45.bin] [--target S68v52.bin]

Both images are normalized once (cached in tmp/): every halfword has the parts zeroed that
differ between the two firmwares even for identical source (BL/BLX targets, literal-pool
offsets, 8-bit immediates of MOV/CMP/ADD/SUB/ADD-sp/pc, branch offsets). A window around the
EL71 address is then searched in the normalized S68; the window grows on each side while it
still matches, and the largest unique match wins. Prints both instruction streams side by side
('*' = differing halfword or literal-pool value, '>' = the asked address).
"""
import argparse
import os

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 0xA0000000


def normalized(path):
    cache = os.path.join(ROOT, 'tmp', os.path.basename(path) + '.norm')
    if os.path.exists(cache) and os.path.getmtime(cache) > os.path.getmtime(path):
        return open(cache, 'rb').read()
    h = np.frombuffer(open(path, 'rb').read(), dtype='<u2').copy()
    nxt = np.roll(h, -1)
    bl = ((h & 0xF800) == 0xF000) & ((nxt & 0xE800) == 0xE800)
    imm8 = (((h & 0xF800) == 0x4800) | ((h & 0xE000) == 0x2000) | ((h & 0xF000) == 0xA000)
            | (((h & 0xF000) == 0xD000) & ((h & 0x0F00) < 0x0E00)))
    b = (h & 0xF800) == 0xE000
    out = h.copy()
    out[imm8] &= 0xFF00
    out[b] &= 0xF800
    out[bl] = 0
    out[np.roll(bl, 1)] = 0
    data = out.tobytes()
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    open(cache, 'wb').write(data)
    return data


def hw(d, o):
    return d[o] | d[o + 1] << 8


def literal(d, o):
    h = hw(d, o)
    if (h & 0xF800) == 0x4800:
        a = ((o + 4) & ~3) + (h & 0xFF) * 4
        if a + 4 <= len(d):
            return int.from_bytes(d[a:a + 4], 'little')
    return None


def hint(h):
    names = {0x2000: 'mov', 0x2800: 'cmp', 0x3000: 'add', 0x3800: 'sub'}
    if (h & 0xF800) in names:
        return f'{names[h & 0xF800]} r{(h >> 8) & 7},#{h & 0xFF:#x}'
    if (h & 0xF800) == 0x4800:
        return f'ldr r{(h >> 8) & 7},[pc]'
    return ''


MAX_EXT = 400  # halfwords
MAX_SEED_HITS = 4000


class Index:
    """Sorted 8-byte grams (at even offsets) of a normalized image, for seed lookups."""

    def __init__(self, ntgt):
        self.ntgt = ntgt
        n = (len(ntgt) - 8) // 2
        buf = np.frombuffer(ntgt, dtype=np.uint8)
        # 8-byte gram at every even offset, as uint64
        grams = np.lib.stride_tricks.as_strided(buf, shape=(n, 8), strides=(2, 1))
        g = grams.copy().view('<u8').ravel()
        self.order = np.argsort(g, kind='stable')
        self.sorted = g[self.order]

    def lookup(self, gram):
        v = np.frombuffer(gram, dtype='<u8')[0]
        lo = np.searchsorted(self.sorted, v, 'left')
        hi = np.searchsorted(self.sorted, v, 'right')
        if hi - lo > MAX_SEED_HITS:
            return None
        return self.order[lo:hi] * 2


def extent(nref, ntgt, ro, to, step):
    """How many halfwords match going from (ro, to) in direction step (+2/-2), not counting the start."""
    n = 0
    while n < MAX_EXT:
        ro, to = ro + step, to + step
        if ro < 0 or to < 0 or ro + 2 > len(nref) or to + 2 > len(ntgt) or nref[ro:ro + 2] != ntgt[to:to + 2]:
            break
        n += 1
    return n


_index = {}


def match(nref, ntgt, o):
    """Return (before, after, target_offset_of_o) of the longest match, if clearly unique."""
    key = id(ntgt)
    if key not in _index:
        _index[key] = Index(ntgt)
    idx = _index[key]
    scores = {}
    for s in (-8, -6, -4, -2, 0, 2, 4, 6):  # seed starts, in bytes relative to o
        hits = idx.lookup(nref[o + s:o + s + 8])
        if hits is None:
            continue
        for p in hits:
            t = int(p) - s
            if t in scores or t < 0:
                continue
            if nref[o:o + 2] != ntgt[t:t + 2]:
                continue
            b = extent(nref, ntgt, o, t, -2)
            f = extent(nref, ntgt, o, t, 2)
            scores[t] = (b, f)
    if not scores:
        return None
    ranked = sorted(scores.items(), key=lambda kv: kv[1][0] + kv[1][1], reverse=True)
    t, (b, f) = ranked[0]
    second = sum(ranked[1][1]) if len(ranked) > 1 else 0
    if b + f < 6 or b + f <= second:
        return None
    match.margin = b + f - second
    return b, f, t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('addrs', nargs='+')
    ap.add_argument('--ref', default=os.path.join(ROOT, 'EL71v45.bin'))
    ap.add_argument('--target', default=os.path.join(ROOT, 'S68v52.bin'))
    ap.add_argument('--quiet', action='store_true', help='only print differing halfwords')
    ap.add_argument('--context', type=int, default=8, help='halfwords shown around the address')
    a = ap.parse_args()
    ref, tgt = open(a.ref, 'rb').read(), open(a.target, 'rb').read()
    nref, ntgt = normalized(a.ref), normalized(a.target)
    for s in a.addrs:
        addr = int(s, 16)
        o = ((addr - BASE) if addr >= BASE else addr) & ~1
        m = match(nref, ntgt, o)
        if m is None:
            print(f'== {BASE + o:08X}: no unique match')
            continue
        b, f, t = m
        print(f'== {BASE + o:08X}: match at {BASE + t:08X} (window -{b}/+{f}, margin {match.margin})')
        for i in range(-min(b, a.context), min(f, a.context) + 1):
            ro, to = o + 2 * i, t + 2 * i
            rh, th = hw(ref, ro), hw(tgt, to)
            rl, tl = literal(ref, ro), literal(tgt, to)
            diff = rh != th and nref[ro:ro + 2] != b'\0\0'
            if rl is not None:
                diff = rl != tl and (rl < 0x100000 or tl < 0x100000)
            if a.quiet and not diff:
                continue
            lit = f'  lit {rl:#x} / {tl:#x}' if rl is not None else ''
            print(f'{">" if i == 0 else " "}{"*" if diff else " "} {BASE + ro:08X} {rh:04X} {hint(rh):16}'
                  f'| {BASE + to:08X} {th:04X} {hint(th):16}{lit}')


if __name__ == '__main__':
    main()
