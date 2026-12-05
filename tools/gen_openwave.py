#!/usr/bin/env python3
"""Generate patches/45_openwave.vkp: the S68v52 Openwave UI skin and pictures (messaging, browser).

  gen_openwave.py

The Openwave UI draws its widgets from a skin (XML, op-uiskin) and PNG resources {u32 id, u32 address,
u32 length}. S68v52 has the same Openwave version drawn for 132x176: same resource ids, a 91x211
widget sheet instead of 220x422, 26x87 dialog icons instead of 58x154, and a skin whose part
coordinates match its sheet. Both are taken over: the S68 PNGs are written over the EL71 PNG area
(they are smaller in total), EL71-only resources are kept, and the skin string (NUL-terminated, no
stored length) is replaced and padded with spaces.
"""
import os
import struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EL71_TABLE = (0xA08AD0C8, 79)
S68_TABLE = (0xA0781264, 78)
EL71_SKIN = (0xA0232858, 15083)
S68_SKIN = (0xA0FEFF4C, 15012)
# skin variables set by A0765D40 (S68 A04AB734) from a string pool: EL71 string address -> S68 value.
# $dialog*: the dialog frame is a 9-part cut of the theme popup picture (bitmaps 1/2/6). S68 cuts its
# 132x132 pictures at x 66 and y 65/66; SE89 themes have 132x116 popup pictures (tools/make_theme.py),
# so the cut is at x 66 and y 58.
SKIN_VARS = [
    (0xA087F656, '$menuheight', '32', '18'),
    (0xA087F659, '$menuheight_2lines', '64', '36'),
    (0xA087F65C, '$dialogparm1', '120', '66'),
    (0xA087F660, '$dialogparm2', '119', '65'),
    (0xA087F664, '$dialogparm3', '115', '58'),
    (0xA087F668, '$dialogparm4', '116', '58'),
    (0xA087F66C, '$dialogtlxy', '0 0', '0 0'),
    (0xA087F674, '$dialogtopxy', '120 0', '66 0'),
    (0xA087F67C, '$dialogtrxy', '121 0', '67 0'),
    (0xA087F684, '$dialogrxy', '120 116', '66 58'),
    (0xA087F68C, '$dialogbrxy', '120 117', '66 58'),
    (0xA087F694, '$dialogbxy', '119 116', '65 58'),
    (0xA087F69C, '$dialogblxy', '0 116', '0 58'),
    (0xA087F6A4, '$dialoglxy', '0 115', '0 57'),
    (0xA087F6AC, '$menutxtbl', '25', '14'),
    (0xA087F6AF, '$bmmenuimgbl', '29', '17'),
    (0xA087F6B2, '$menuimgbl', '27', '15'),
    (0xA087F6B5, '$selcapwidth', '4', '59'),
    (0xA087F6B9, '$selcapxy', '228 0', '61 0'),
    (0xA087F6C1, '$selmidwidth', '224', '2'),
    (0xA087F6C5, '$selmidxy', '4 0', '59 0'),
    (0xA087F6CD, '$protxty', '16', '12'),
    (0xA087F6D0, '$proacth', '26', '15'),
]
# skin variables set with %d from an imm8 (movs r2, #imm): address, name, EL71, S68 (A04ABDEA, A04ABE08)
# softkey popup (the Options menus of messaging and the browser): EL71 240x232, aligned to the bottom;
# S68 A0FFEF28 128x132 centred, with height = the SE89 main area (176 - 38 - 22)
EL71_SKPOPUP = 0xA0241ABC
S68_SKPOPUP = 0xA0FFEF28
SKPOPUP_SIZE = (b"width='128' height='132'", b"width='128' height='116'")
SKIN_INTS = [(0xA07663AE, '$tabheight', 0x20, 0x14), (0xA07663CC, '$tabwidth', 0x28, 0x14)]


def table(d, start, n):
    return [struct.unpack_from('<III', d, start - 0xA0000000 + 12 * k) for k in range(n)]


def diff_lines(base, addr, new):
    o = addr - 0xA0000000
    out = []
    for k in range(0, len(new), 32):
        old = base[o + k:o + k + len(new[k:k + 32])]
        if old != new[k:k + 32]:
            out.append(f'{o + k:07X}: {old.hex().upper()} {new[k:k + 32].hex().upper()}')
    return out


def main():
    base = open(os.path.join(ROOT, 'SE89_initial.bin'), 'rb').read()
    s68 = open(os.path.join(ROOT, 'S68v52_en.bin'), 'rb').read()
    E = table(base, *EL71_TABLE)
    S = {i: (p, n) for i, p, n in table(s68, *S68_TABLE)}

    area = min(p for _, p, _ in E)
    end = max(p + n for _, p, n in E)
    blob = bytearray()
    placed = {}
    entries = []
    for rid, p, n in E:
        src, key = (s68, ('s68',) + S[rid]) if rid in S else (base, ('el71', p, n))
        if key not in placed:
            q = key[1] - 0xA0000000
            placed[key] = area + len(blob)
            blob += src[q:q + key[2]]
            while len(blob) % 4:
                blob.append(0)
        entries.append((rid, placed[key], key[2], key[0]))
    if area + len(blob) > end:
        raise SystemExit(f'{len(blob)} bytes do not fit in {end - area}')

    lines = [f';PNG resources, {area:08X}..{area + len(blob):08X} (over the EL71 ones)', '']
    lines += diff_lines(base, area, bytes(blob))
    lines += ['', ';Resource table {u32 id, u32 address, u32 length}']
    for k, (rid, p, n, src) in enumerate(entries):
        ea = EL71_TABLE[0] + 12 * k
        new = struct.pack('<III', rid, p, n)
        for line in diff_lines(base, ea, new):
            lines.append(f'{line} ; {rid} ({src})')

    skin = s68[S68_SKIN[0] - 0xA0000000:][:S68_SKIN[1]]
    if not skin.startswith(b'<?xml') or not skin.endswith(b'</op-uiskin>') or len(skin) > EL71_SKIN[1]:
        raise SystemExit('unexpected S68 skin')
    old = base[EL71_SKIN[0] - 0xA0000000:][:EL71_SKIN[1]]
    if not old.endswith(b'</op-uiskin>'):
        raise SystemExit('unexpected EL71 skin')
    lines += ['', f';op-uiskin at {EL71_SKIN[0]:08X}: the S68v52 skin ({S68_SKIN[0]:08X}), padded with spaces']
    lines += diff_lines(base, EL71_SKIN[0], skin + b' ' * (EL71_SKIN[1] - len(skin)))

    o = S68_SKPOPUP - 0xA0000000
    sk = s68[o:s68.index(b'\0', o)]
    if b'<softkey-popup ' not in sk or SKPOPUP_SIZE[0] not in sk:
        raise SystemExit('unexpected S68 softkey-popup')
    sk = sk.replace(*SKPOPUP_SIZE)
    o = EL71_SKPOPUP - 0xA0000000
    old = base[o:base.index(b'\0', o)]
    if b"<softkey-popup width='240' height='232'" not in old or len(sk) > len(old):
        raise SystemExit('unexpected EL71 softkey-popup')
    lines += ['', f';softkey-popup at {EL71_SKPOPUP:08X}: the S68v52 one ({S68_SKPOPUP:08X}), 128x116, padded with spaces']
    lines += diff_lines(base, EL71_SKPOPUP, sk + b' ' * (len(old) - len(sk)))

    lines += ['', ';Skin variables (string pool used by A0765D40), S68 values']
    starts = sorted(a for a, *_ in SKIN_VARS) + [0xA087F6D3]
    for addr, name, old, new in SKIN_VARS:
        o = addr - 0xA0000000
        room = starts[starts.index(addr) + 1] - addr
        cur = base[o:o + room]
        if cur.split(b'\0')[0] != old.encode() or len(new) + 1 > room:
            raise SystemExit(f'{name}: {cur!r} / {new!r} in {room}')
        nb = new.encode().ljust(room, b'\0')
        if nb != cur:
            lines.append(f'{o:07X}: {cur.hex().upper()} {nb.hex().upper()} ; {name} {old} -> {new}')
    for addr, name, old, new in SKIN_INTS:
        o = addr - 0xA0000000
        if base[o] != old or base[o + 1] != 0x22:
            raise SystemExit(f'{name}: unexpected code at {addr:08X}')
        lines.append(f'{o:07X}: {old:02X} {new:02X} ; {name} {old} -> {new}')

    path = os.path.join(ROOT, 'patches', '45_openwave.vkp')
    text = [';EL71v45', ';SE89: S68v52 Openwave skin and pictures (132x176)',
            ';Generated by tools/gen_openwave.py, do not edit by hand', ''] + lines + ['']
    open(path, 'wb').write('\r\n'.join(text).encode('cp1251'))
    print(f'wrote {os.path.relpath(path, ROOT)}: {len(blob)} bytes of PNG data, '
          f'{sum(1 for e in entries if e[3] == "el71")} EL71 resources kept')


if __name__ == '__main__':
    main()
