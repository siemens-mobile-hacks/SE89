#!/usr/bin/env python3
"""List 8-bit immediates (MOV/CMP/ADD/SUB rX,#imm) in an EL71v45 code range whose S68v52 counterpart
(found with xmatch) has a different value.

  scanimm.py START END
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xmatch  # noqa: E402

ROOT = xmatch.ROOT
OPS = {0: 'mov', 1: 'cmp', 2: 'add', 3: 'sub'}


def main():
    lo, hi = (int(a, 16) - 0xA0000000 for a in sys.argv[1:3])
    e = open(os.path.join(ROOT, 'EL71v45.bin'), 'rb').read()
    s = open(os.path.join(ROOT, 'S68v52_en.bin'), 'rb').read()
    ne = xmatch.normalized(os.path.join(ROOT, 'EL71v45.bin'))
    ns = xmatch.normalized(os.path.join(ROOT, 'S68v52_en.bin'))
    for o in range(lo, hi, 2):
        h = struct.unpack_from('<H', e, o)[0]
        if (h & 0xE000) != 0x2000:
            continue
        m = xmatch.match(ne, ns, o)
        if not m:
            continue
        t = m[2]
        g = struct.unpack_from('<H', s, t)[0]
        if (g & 0xFF00) == (h & 0xFF00) and (g & 0xFF) != (h & 0xFF):
            print(f'{0xA0000000 + o:08X} {OPS[(h >> 11) & 3]} r{(h >> 8) & 7},#{h & 0xFF:#x}  '
                  f'S68 {0xA0000000 + t:08X} #{g & 0xFF:#x}  (match -{m[0]}/+{m[1]})')


if __name__ == '__main__':
    main()
