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
# Openwave XML documents (NUL-terminated) that S68v52 has with only the geometry changed: EL71 address,
# S68 address, root element, where it is shown. Each is replaced by the S68 one, padded with spaces.
XML_DOCS = [
    (0xA021A13C, 0xA0FD7E4C, b'<drafts ', 'Messages > Draft list'),
    (0xA022336C, 0xA0FE0E70, b'<saved ', 'Messages > Archive (saved) list'),
    (0xA0225BB4, 0xA0FE36B4, b'<outbox ', 'Messages > Outbox list'),
    (0xA022F59C, 0xA0FECDB4, b'<sent ', 'Messages > Sent list'),
    (0xA02373B8, 0xA0FF4A64, b'<inbox ', 'Messages > Inbox list'),
    (0xA0221BE8, 0xA0FDF904, b'<phrases-menu ', 'Messages > Templates > Text modules list'),
    (0xA0222CC4, 0xA0FE08D4, b'<layer ', 'settings menu with Reorder'),
    (0xA023DFE0, 0xA0FFB630, b'<layer ', 'settings menu'),
    (0xA0228AD0, 0xA0FE6578, b'<compose-composer ', 'message editor (item menu)'),
    (0xA022B9FC, 0xA0FE9380, b'<compose-composer ', 'message editor (item menu)'),
    (0xA02421B8, 0xA0FFF624, b'<compose-composer ', 'message editor (item menu)'),
    (0xA022E0EC, 0xA0FEB9BC, b'<mixedView ', 'e-mail viewer with attachments'),
    (0xA0231E1C, 0xA0FEF630, b'<view ', 'folder menu'),
    (0xA02402A0, 0xA0FFD7E4, b'<view ', 'MMS player (slides) attachment menu'),
    (0xA0245F30, 0xA100334C, b'<compose-attachments ', 'e-mail editor attachments'),
    (0xA0246C48, 0xA1003FAC, b'<view ', 'folder menu with tabs'),
    (0xA0220F18, 0xA0FDEC34, b'<textViewer ', 'text viewer (separator bar 25 -> 13)'),
    (0xA0247894, 0xA1004AD8, b'<smsView ', 'SMS viewer (separator bar 25 -> 13)'),
    (0xA023ABD8, 0xA0FF8280, b'<layer ', 'MMS viewer header (row spacer -18 -> -8)'),
    (0xA023FAEC, 0xA0FFD030, b'<editurl-app ', 'browser Enter address (margin 8 -> 4)'),
    (0xA019CA64, 0xA0162EA0, b'<upshowurl-app', 'browser Show URL (text height 23 -> 15)'),
    (0xA019CD45, 0xA0163181, b'<upshowtxt-app', 'browser text dialog (text height 23 -> 15)'),
    (0xA0883C8E, 0xA0541C46, b'<upbrowsersetup-app', 'browser settings (text height 26 -> 15)'),
    (0xA0885200, 0xA05431B8, b'<upprotocolsetup-app', 'browser protocol settings (text height 26 -> 15)'),
    (0xA08B660F, 0xA0785757, b'<wml', 'browser sie:team-page (picture 240x234 -> 130x130)'),
    # menu item templates that A0765D40 sets as skin variables (literal pool A0765C70, S68 A04AB688)
    (0xA087FB94, 0xA053D94C, b'<box ', 'default menu item template, text rows (A0765B02)'),
    (0xA0880230, 0xA053DEDC, b'<box ', 'default menu item template, icon and text rows (A0765B16)'),
]
# team.svg of sie:team-page: {u32 id, u32 RAM, u32 length, u32 address} entry, EL71 and S68 (no NUL)
EL71_SVG = (0xA07C4CD0, 0xA08991A4, 0x25D8)
S68_SVG = (0xA0774D50, 0x25BF)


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

    lines += ['', ';XML documents: the S68v52 ones (same content, 132x176 geometry), padded with spaces']
    for ea, sa, root, what in XML_DOCS:
        o = sa - 0xA0000000
        new = s68[o:s68.index(b'\0', o)]
        o = ea - 0xA0000000
        old = base[o:base.index(b'\0', o)]
        if root not in new[:200] or root not in old[:200] or len(new) > len(old):
            raise SystemExit(f'unexpected XML document at {ea:08X} / {sa:08X}')
        lines.append(f';{ea:08X} ({sa:08X}): {what}')
        lines += diff_lines(base, ea, new + b' ' * (len(old) - len(new)))

    entry, addr, n = EL71_SVG
    o = addr - 0xA0000000
    new = s68[S68_SVG[0] - 0xA0000000:][:S68_SVG[1]]
    if (struct.unpack_from('<I', base, entry + 8 - 0xA0000000) != (n,) or not base[o:o + n].endswith(b'</svg>')
            or not new.endswith(b'</svg>') or b'width="240" height="234"' not in base[o:o + 300]):
        raise SystemExit('unexpected team.svg')
    lines += ['', f';team.svg at {addr:08X} (sie:team-page): the S68v52 one ({S68_SVG[0]:08X}, 130x130), '
              'and its length in the file entry']
    lines += diff_lines(base, addr, new)
    lines += diff_lines(base, entry + 8, struct.pack('<I', S68_SVG[1]))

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
