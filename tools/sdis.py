#!/usr/bin/env python3
"""Thumb disassembly of a flash range: sdis.py <fullflash> <start> <end>"""
import sys
import capstone

f, a, b = sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3], 16)
d = open(f, 'rb').read()
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
for i in md.disasm(d[a - 0xA0000000:b - 0xA0000000], a):
    extra = ''
    if i.mnemonic.startswith('ldr') and '[pc' in i.op_str:
        lit = ((i.address + 4) & ~3) + int(i.op_str.split('#')[-1].rstrip(']'), 0)
        o = lit - 0xA0000000
        extra = f'  ; ={int.from_bytes(d[o:o + 4], "little"):#x}'
    print(f'{i.address:08X}  {i.mnemonic:8} {i.op_str}{extra}')
