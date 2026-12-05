#!/usr/bin/env python3
"""Icon source sets: icons/<set>/NNNN.png replaces EL71 picture NNNN (PIT index) in patches/40_pictures.vkp.

  icons.py el71-scaled           EL71 pictures scaled by 132/240 (16 px status icons by 16/24)
  icons.py s75v40 [--min-sim S]  S75v40 pictures paired with EL71 ones, plus sources.csv
  icons.py drawn                 hand-made icon bar status icons (icons/drawn) from S75v40 parts
  icons.py sheet SET [--rows A:B] [--out tmp/sheet.png]   EL71 picture next to the set's picture

tools/gen_pics.py takes the first set in its --icons list that has a picture and scales the EL71
picture for the rest, so a set may be partial and any PNG (RGBA) can be dropped into a set.

Pairing EL71 with S75v40: both picture tables come from the same resource list with pictures added
and removed. The firmwares' picture name tables ({char *name, u32 id, u32 next} hash table used by
the Java main menu, EL71 A0CB395C, S75 A0CEB330) name about 170 pictures in both: main menu icons,
animation frames, header icons, settings headlines, check/radio boxes. Those pairs are anchors;
the pictures between two anchors are aligned with pit.align() on the thumbnail similarity. A pair
is kept if it is named, has similarity >= --min-sim, or has similarity >= RUN_SIM and its neighbours
are paired with the neighbouring S75 pictures (a run of at least 3). Between two kept pairs, as
many EL71 as S75 pictures left unpaired are paired in order ('order'). EXCLUDE lists wrong pairs
found by looking at the sheet, MANUAL adds pairs it misses. The rest keeps the scaled EL71 picture.

The icon bar battery and network pictures are not paired by look: they are taken from what the
S68 code shows in the same state (ICONBAR_*), see "Icon bar pictures" below.
"""
import argparse
import csv
import os
import struct
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pit  # noqa: E402

ROOT = pit.ROOT
ICONS = os.path.join(ROOT, 'icons')
AREA = (0xA1B07068, 0xA1FEBA46)
SCALE = 132 / 240
SCALE_ICONBAR = 16 / 24
NAMES = {'el71': (0xA0CB395C, 266), 's75v40': (0xA0CEB330, 242)}
RUN_SIM = 0.1
GAP = 0.1
ORDER_SIM = float(os.environ.get('ORDER_SIM', 0.05))
# EL71 pictures whose automatic pair is wrong (checked on the icons.py sheet).
EXCLUDE = {1545, 1546}
# Contacts header 302 (book; Contacts, the new entry form): S75 342 is a green phone, S68 342 the book;
# icons/drawn has the S68 one
EXCLUDE |= {302}
# Pairs the similarity cannot find because the art differs: the editor input mode indicators (pen/T9 +
# Abc/abc/123/...), the 'next character' arrows and the character counter bars. EL71 1261..1305 are S75
# 1303..1347 in the same order; EL71 1306/1307 (T9 Pinyin simplified/traditional) have one S75 picture
# (1348, T9 Pinyin), then EL71 1308..1317 are S75 1348..1357; 1316/1317 are the error (red X) and
# warning (red !) feedback icons, EL71 58 px wide art that, scaled to 32 px, touched the popup text.
MANUAL = {**{i: i + 42 for i in range(1261, 1306)}, 1306: 1348, 1307: 1348,
          **{i: i + 40 for i in range(1308, 1318)}}
# My stuff folders (EL71 flat art, S75 3D art: low similarity): 1033 folder in two-line lists, S75 open
# folder; 951 My stuff header folder, S75 header folder.
MANUAL.update({1033: 1063, 951: 983})
# Ring volume levels 0..5 (Settings > Ringtones > Volume row): EL71 draws level bars, S75 (and S68
# 1542..1547) a bell that fills its box.
MANUAL.update({1480 + k: 1524 + k for k in range(6)})
# Icon bar status icons (middle of the icon bar: alarm, keypad lock, Bluetooth, call divert, GPRS,
# ...). The neighbours of these were paired, these not (EL71 and S75 art differ), so they stayed scaled
# EL71 11x11 next to 14x14 S75 ones: the 14 px silent bell (450) looked big next to the 11 px key (515).
# Same order in both tables, checked on a sheet; EL71 483 (2+1), 485, 516..522 have no S75 picture.
MANUAL.update({449: 498, 453: 502, 455: 504, 480: 529, 481: 530, 482: 531, 484: 532,
               **{i: i + 47 for i in range(493, 500)}, 508: 557, 514: 563, 515: 564, 523: 568,
               599: 590, 600: 591})
# Ring volume screen (Settings > Ringtones > Volume): muted, levels 1..5, crescendo. EL71 a speaker
# over level bars, S75 (and S68 1534..1540) a note box filled to the level over a 0..5 scale.
MANUAL.update({1472 + k: 1516 + k for k in range(7)})
# Contacts: number/e-mail type icons ("Phone private" 335/349 and the rest) and the list/form/detail tab icons (Groups 370 was orange mush). EL71 304..379
# are S75 343..418 in the same order (offset 39), 303 (two heads and a card) and 345 (green dot) have
# no S75 picture (icons/drawn); S75 417/418 (378/379, copy arrows) are 18 px wide, the EL71 slot 16
# (narrowed in icons/drawn). 305 (house) is below.
# Checked on sheets against the S68 shots (same ids as S75 here).
MANUAL.update({**{i: i + 39 for i in [304, *range(306, 315), *range(316, 345), *range(347, 359),
                                                362, 367, *range(370, 375), 377]}})
# Idle Inbox (f1) tab icons 1674/1676/1677, unit converter categories 1680..1687 and their neighbours:
# EL71 1644..1692 are S75 1699..1747 (offset 55; S68 + 18). 1664/1666 are below; S75 1701 (1646) is
# 18 px wide (narrowed in icons/drawn).
MANUAL.update({i: i + 55 for i in [1649, 1654, 1658, 1660, 1667, 1673, 1674, 1676, 1677, 1680, 1681,
                                   1682, 1684, 1686, 1687]})
# Pairs found through tables of picture ids that both firmwares have, with the neighbours mapped: the
# reminder/event type icons (EL71 A0810E04, S75 A0661604, S68 A051E900: alarm 1664 -> 1719 alarm
# clock with "!", task 1666 -> 1721 list with "!") and the contact field type icons (EL71 A0C63E1C
# and A119FE8C, S75 A0C9FC38 and A0901F40): 305 (house, "private") -> 344, the S75 casual person.
MANUAL.update({1664: 1719, 1666: 1721, 305: 344})
# Softkey and tab icons, offset 42 (S68 + 18): centre softkey "change" 1242 (faint EL71 arrows), pause/
# play/record/... softkeys 1249..1256, Online status tabs 1228..1232, Media player header 1156 and tabs
# 1161..1164. 773 and 837 are the same picture as 1232 (Online status tab 3).
MANUAL.update({1242: 1284, **{i: i + 42 for i in [1249, 1250, 1251, 1253, 1254, 1256, 1228, 1230, 1231, 1232,
                                                    1156, 1161, 1162, 1163, 1164]},
               773: 744, 837: 808})
# Spinner arrows around a choice field (Unit converter category, contact form): 841 down, 842 right,
# 843 left, and 845 (gear with "!"); EL71 838..846 are S75 809..817.
MANUAL.update({i: i - 29 for i in (841, 842, 843, 845)})
# Appointments/Tasks list alarm indicator (S75 "1H"), Sound recorder/Dictaphone headers and the
# Remote sync screens (Last sync tabs 1599..1604, transfer pictures 1577/1578).
MANUAL.update({50: 68, **{i: i + 46 for i in range(1573, 1579)},
               **{i: i + 55 for i in range(1599, 1605)}})
# Hourglass animation (media player "Refreshing database" popup A08B4898, list A0C6D448): EL71 1318..1321
# sand running down, 1322/1323 the glass turning. S75 (and S68) have 8 sand frames 1358..1365 and the
# turn 1366/1367, all 26x87 with the glass at the same place. Every EL71 frame gets an S75 one (sand
# frames spread over the S75 ones): with two of them scaled EL71 art the glass jumped between frames.
MANUAL.update({1318: 1358, 1319: 1360, 1320: 1363, 1321: 1365, 1322: 1366, 1323: 1367})
# Media player wave animation (Options > Show animat.; frame list A08978CC, drawn by A07B2540): EL71 has 9
# frames 1108..1116, S75 15 (1138..1152, S68 1156..1170, all 124x68). Two were paired, the other seven were
# scaled EL71 121x50: the player places and clears the animation with one size, so the 68 px frames left
# their lower rows on the screen. The EL71 frames take S75 frames spread over the whole S75 animation.
MANUAL.update({1108 + k: 1138 + round(k * 14 / 8) for k in range(9)})
# Its other modes (A07B3B2C sets the mode, the frame count and the size of the first frame): 2 = online
# media (rtsp: streaming, set by MediaCSM_UpdateWidgetAndLoad), frames 1119..1121 (A08978F4), a circle
# filling between phone and server; 3 = 1127..1129 + picture 1 (A0897904), a streak moving to the server;
# 4 = 1122..1126 (A0897918), an arrow shrinking to nothing. No caller sets 3 or 4. Six were paired
# by run (1128 with a S75 mode 4 frame), five stayed scaled EL71 121x50 next to S75 101x36 ones.
# S75 (and S68 + 18) have the same animations with more frames: 1155..1160, 1168..1171, 1161..1167.
MANUAL.update({1119: 1156, 1120: 1158, 1121: 1160, 1127: 1168, 1128: 1169, 1129: 1170,
               1122: 1161, 1123: 1162, 1124: 1164, 1125: 1165, 1126: 1167})
# Icon bar status icons without an S75 picture of their own: divert on both lines (483, "2+1") gets the
# plain divert picture; media play/pause (518/519) the S75 softkey play/pause; the message transfer
# icons 520..522 (envelope, arrow in/both/out) the S75 mailbox with the same arrows (S75 565..567 sit
# between the same neighbours, 564 key and 568). 485, 516, 517 and 598 are in icons/drawn.
MANUAL.update({483: 529, 518: 1292, 519: 1291, 520: 565, 521: 566, 522: 567})
# Time zones (romized Java worldclock): world map 1606 and the 37 zone overlays 1607..1643, EL71
# 240x130 art. S75 (= S68 1679..1716) has the 144x71 map the zone x values in the Java code are made
# for. Zone k (WorldClockCore zone list order) loads EL71 1607 + k and S68 1680 + k (seen in a PIT
# load trace while stepping through the zones), so the pictures pair in order.
MANUAL.update({1606 + k: 1661 + k for k in range(38)})
# Openwave header scroll arrows 89..92 (down, none, both, up; drawn by A06D8BC2): the up arrow is EL71
# 37x26 flat art, S75 a 11x14 arrow like its neighbours.
MANUAL.update({92: 112})

# Alarm clock: 3 alarm on (main screen, Set), ringing animation 5, 6 (waves) and 7 (no waves). S75 has
# 6 frames (5..9 growing waves, 10 none); EL71 5/6 get the S75 double-wave frames S68 shows (7, 8).
MANUAL.update({3: 3, 5: 7, 6: 8, 7: 10})

# Phone identity (*#06#, Settings > Phone settings > Phone identity): header icon 1497 (EL71 "ID" +
# phone, S75 1541 phone with "i"), tab icons 1501 (Identity no., "ID" + phone) and 1500 (Device check,
# phone with a red arrow). EL71 1494..1502 are S75 1538..1546 (offset 44); S68 and S75 draw 1541,
# 1545 and 1544 on these screens (found in their shots), 1498/1499 (tabs 2, 3) were paired already.
MANUAL.update({1497: 1541, 1500: 1544, 1501: 1545})

# Countdown (romized Java, Extras > Countdown): header icon 385, the small stopwatch with a pie (EL71
# 37x26, scaled 20x14). Its dial frames 380..384 are paired with S75 419..427; S75 (= S68) 429 after them
# is the 18x14 header icon the S68 Countdown shows.
MANUAL.update({385: 429})

# Icon bar pictures. S68 and S75 have the same pictures here, S75 id = S68 id - 2.
# Battery (EL71 A05C2200, S68 A0267528 pick the picture of the same charge state): EL71 458..479
# and S68 509..530 are in the same order.
ICONBAR_BATTERY = {i: i + 49 for i in range(458, 480)}
# Network (EL71 A05C244A, S68 A0267F9E): 6 signal levels, weakest first. EL71 has 12 tables
# (RAM A8F594E0, filled at start-up): line (none, 1, 2) x data label (none, GPRS, EDGE) in the
# picture, the label-less ones twice. S68 has 3 tables (RAM A8E81AD0) and no label (it shows GPRS
# as a separate icon). The label variants are the S75 signal picture with the label drawn over its
# lower right as in EL71: EL71 writes it in a light box (22x9, 4x7 glyphs) over the lower half of the
# bars at the right; here a 17x7 box at LABEL_XY with the EL71 glyphs redrawn at 3x5.
ICONBAR_NET_EL71 = {
    ('', ''): ([547, 559, 571, 583, 595, 535], [545, 557, 569, 581, 593, 533]),
    ('1', ''): ([539, 551, 563, 575, 587, 527], [537, 549, 561, 573, 585, 525]),
    ('2', ''): ([543, 555, 567, 579, 591, 531], [541, 553, 565, 577, 589, 529]),
    ('', 'GPRS'): ([546, 558, 570, 582, 594, 534],),
    ('1', 'GPRS'): ([538, 550, 562, 574, 586, 526],),
    ('2', 'GPRS'): ([542, 554, 566, 578, 590, 530],),
    ('', 'EDGE'): ([544, 556, 568, 580, 592, 532],),
    ('1', 'EDGE'): ([536, 548, 560, 572, 584, 524],),
    ('2', 'EDGE'): ([540, 552, 564, 576, 588, 528],),
}
ICONBAR_NET_S75 = {'': [574, 577, 580, 583, 586, 571], '1': [572, 575, 578, 581, 584, 569],
                   '2': [573, 576, 579, 582, 585, 570]}
LABEL_XY = (12, 7)
LABEL_PAPER, LABEL_INK = (232, 236, 232, 255), (104, 48, 40, 255)  # EL71 label colours
GLYPHS = {'G': ('.##', '#..', '#.#', '#.#', '.##'), 'P': ('##.', '#.#', '##.', '#..', '#..'),
          'R': ('##.', '#.#', '##.', '#.#', '#.#'), 'S': ('.##', '#..', '.#.', '..#', '##.'),
          'E': ('###', '#..', '###', '#..', '###'), 'D': ('##.', '#.#', '#.#', '#.#', '##.')}


def el71():
    f = pit.Flash(os.path.join(ROOT, 'EL71v45.bin'))
    return f, pit.el71_pit(f)


def in_area(e):
    return AREA[0] <= e[3] < AREA[1]


def scale(img):
    h, w = img.shape[:2]
    f = SCALE_ICONBAR if h == 16 else SCALE
    nw, nh = max(1, round(w * f)), max(1, round(h * f))
    if (nw, nh) == (w, h):
        return img
    im = Image.fromarray(img, 'RGBA').convert('RGBa').resize((nw, nh), Image.Resampling.LANCZOS)
    return np.array(im.convert('RGBA'))


def binary_alpha(img, typ):
    """What the PIT encoding keeps of the alpha: all of it for ARGB, a threshold for the rest."""
    if typ & 0x7F == 0xA:
        return img
    img = img.copy()
    img[..., 3] = np.where(img[..., 3] >= 128, 255, 0)
    return img


def save(img, path):
    Image.fromarray(img, 'RGBA').save(path, optimize=True)


def make_scaled():
    f, E = el71()
    out = os.path.join(ICONS, 'el71-scaled')
    os.makedirs(out, exist_ok=True)
    n = 0
    for i, e in enumerate(E):
        img = pit.safe_decode(f, *e) if in_area(e) else None
        if img is None:
            continue
        save(binary_alpha(scale(img), e[2]), os.path.join(out, f'{i:04d}.png'))
        n += 1
    print(f'wrote {n} pictures to {os.path.relpath(out, ROOT)}')


def names(f, fw):
    """Picture name table -> {name: id}."""
    addr, count = NAMES[fw]
    out = {}
    for k in range(count):
        a, i, nxt = struct.unpack('<III', f.bytes(addr + 12 * k, 12))
        o = a - 0xA0000000
        out[f.d[o:f.d.index(b'\0', o)].decode('latin1')] = i
    return out


def anchors(fe, fs, ns):
    """Named pairs (EL71 id, S75 id). Animation frames: EL71 has 5 per main menu entry, S75 up to
    12; the EL71 frames take S75 frames spread over the whole S75 animation."""
    ne, nsn = names(fe, 'el71'), names(fs, 's75v40')
    pairs = {}
    anims = {}
    for k, i in ne.items():
        if k.startswith('TXT') or k not in nsn or i <= 1 or nsn[k] >= ns:
            continue
        if '_A_' in k:
            anims.setdefault(k.rsplit('_', 1)[0], []).append((k, i))
        else:
            pairs[i] = nsn[k]
    for base, frames in anims.items():
        el = sorted(i for _, i in frames)
        s75 = sorted(v for k, v in nsn.items() if k.rsplit('_', 1)[0] == base and v < ns)
        for k, i in enumerate(el):
            pairs[i] = s75[k * len(s75) // len(el)]
    # keep them in order in both tables (an alignment cannot cross)
    out, last = {}, -1
    for i in sorted(pairs):
        if pairs[i] > last:
            out[i] = last = pairs[i]
    return out


def pair_s75(min_sim):
    fe, E = el71()
    path, addr, count = pit.FIRMWARES['s75v40']
    fs = pit.Flash(path)
    S = pit.sgold_pit(fs, addr, count)
    A, B = pit.load(fe, E), pit.load(fs, S)
    sim = pit.similarity(A, B)
    named = anchors(fe, fs, count)
    pairs = dict(named)
    bounds = [(-1, -1)] + sorted(named.items()) + [(len(E), count)]
    for (i0, j0), (i1, j1) in zip(bounds, bounds[1:]):
        if i1 - i0 > 1 and j1 - j0 > 1:
            seg = pit.align(sim[i0 + 1:i1, j0 + 1:j1], GAP)
            pairs.update({i0 + 1 + a: j0 + 1 + b for a, b in seg.items()})
    keep = {}
    for i, j in pairs.items():
        s = float(sim[i, j])
        run = (pairs.get(i - 1) == j - 1) + (pairs.get(i + 1) == j + 1)
        if i in named:
            how = 'name'
        elif s >= min_sim:
            how = 'similar'
        elif s >= RUN_SIM and run == 2:
            how = 'run'
        else:
            continue
        keep[i] = (j, s, how)
    # unpaired stretches of the same length on both sides, between two kept pairs: same pictures in order
    done = sorted(keep.items())
    for (i0, (j0, *_)), (i1, (j1, *_)) in zip(done, done[1:]):
        if i1 - i0 == j1 - j0 > 1:
            for k in range(1, i1 - i0):
                if float(sim[i0 + k, j0 + k]) >= ORDER_SIM:
                    keep[i0 + k] = (j0 + k, float(sim[i0 + k, j0 + k]), 'order')
    for i in EXCLUDE:
        keep.pop(i, None)
    for i, j in MANUAL.items():
        keep[i] = (j, float(sim[i, j]), 'manual')
    return fe, E, fs, S, A, B, keep


def with_label(net, text):
    """Signal picture with a one-line data label over its lower right, as in the EL71 pictures:
    dark glyphs in a light box, 1 px around and between the letters."""
    img = net.copy()
    x0, y0 = LABEL_XY
    img[y0:y0 + 7, x0:x0 + 4 * len(text) + 1] = LABEL_PAPER
    for k, ch in enumerate(text):
        for y, row in enumerate(GLYPHS[ch]):
            for x, v in enumerate(row):
                if v == '#':
                    img[y0 + 1 + y, x0 + 1 + 4 * k + x] = LABEL_INK
    return img


def iconbar(B):
    """EL71 id -> (picture, source) for the icon bar battery and network pictures."""
    out = {i: (B['img'][j], str(j)) for i, j in ICONBAR_BATTERY.items()}
    for (line, label), tables in ICONBAR_NET_EL71.items():
        for table in tables:
            for i, j in zip(table, ICONBAR_NET_S75[line]):
                net = B['img'][j]
                out[i] = (with_label(net, label), f'{j}+{label}') if label else (net, str(j))
    return out


def make_s75(min_sim):
    fe, E, fs, S, A, B, keep = pair_s75(min_sim)
    bar = iconbar(B)
    for i in bar:
        keep.pop(i, None)
    out = os.path.join(ICONS, 's75v40')
    os.makedirs(out, exist_ok=True)
    for name in os.listdir(out):
        if name.endswith('.png'):
            os.unlink(os.path.join(out, name))
    rows = []
    for i, (j, s, how) in sorted(keep.items()):
        img = B['img'][j]
        if img is None or not in_area(E[i]):
            continue
        h, w = img.shape[:2]
        if w > E[i][0] or h > E[i][1]:
            continue
        save(img, os.path.join(out, f'{i:04d}.png'))
        rows.append((i, j, f'{s:.3f}', how, f'{E[i][0]}x{E[i][1]}', f'{w}x{h}'))
    for i, (img, src) in bar.items():
        save(img, os.path.join(out, f'{i:04d}.png'))
        rows.append((i, src, '', 'iconbar', f'{E[i][0]}x{E[i][1]}', f'{img.shape[1]}x{img.shape[0]}'))
    rows.sort(key=lambda r: r[0])
    with open(os.path.join(out, 'sources.csv'), 'w', newline='') as fh:
        wr = csv.writer(fh)
        wr.writerow(['el71', 's75v40', 'similarity', 'paired_by', 'el71_size', 'size'])
        wr.writerows(rows)
    by = {}
    for r in rows:
        by[r[3]] = by.get(r[3], 0) + 1
    print(f'wrote {len(rows)} pictures to {os.path.relpath(out, ROOT)} ({by})')


# Hand-made icon bar status icons for EL71 pictures that S68/S75 have none for (icons/drawn), from
# S75v40 parts and pixel maps in the S75 icon bar style (14x14, dark outlines, no scaling).
# o outline, f fill, h highlight, b blue; '.' transparent.
GREEN = {'o': (16, 48, 8), 'f': (128, 196, 32), 'h': (208, 252, 104), 'b': (0, 76, 224)}
ARROW_RIGHT = ('....o...',
               '....ho..',
               'oooohfo.',
               'ohhhhffo',
               'offffff.',
               'ooooofo.',
               '....oo..',
               '....o...')
ARROW_BENT = ('.......o..',
              '.......ho.',
              '.ooooooohfo',
              '.ohhhhhhffo',
              '.offffffff.',
              '.offoooofo.',
              '.ofo...oo..',
              '.ofo...o...',
              '.ooo.......')
WAVES = ('.........b...',
         '.......b..b..',
         '........b..b.',
         '........b..b.',
         '........b..b.',
         '........b..b.',
         '........b..b.',
         '.......b..b..',
         '.........b...')


def paint(img, rows, x0, y0, pal):
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in pal and 0 <= y0 + y < img.shape[0] and 0 <= x0 + x < img.shape[1]:
                img[y0 + y, x0 + x] = (*pal[ch], 255)


def part(src, x0, y0, x1, y1, dst, dx, dy):
    """Copy the opaque pixels of src[y0:y1, x0:x1] to dst at dx, dy."""
    p = src[y0:y1, x0:x1]
    sub = dst[dy:dy + p.shape[0], dx:dx + p.shape[1]]
    sub[p[..., 3] > 0] = p[p[..., 3] > 0]


def narrow(img, w):
    """Drop the empty columns, then the columns most like their left neighbour, until w wide."""
    img = img[:, [x for x in range(img.shape[1]) if img[:, x, 3].any()]]
    while img.shape[1] > w:
        d = [np.abs(img[:, x].astype(int) - img[:, x - 1].astype(int)).sum() for x in range(1, img.shape[1])]
        img = np.delete(img, 1 + int(np.argmin(d)), 1)
    return img


def green_dot(size=14):
    """A green disc with a dark outline and centre, light at the top left."""
    img = np.zeros((size, size, 4), np.uint8)
    c = (size - 1) / 2
    for y in range(size):
        for x in range(size):
            r = ((x - c) ** 2 + (y - c) ** 2) ** 0.5
            if r > 5.0:
                continue
            if r > 4.0:
                col = (16, 64, 8)
            elif r <= 1.6:
                col = (8, 32, 0)
            else:
                k = min(1, max(0, 0.5 + (x + y - 2 * c) / 10))
                col = tuple(int(u * (1 - k) + v * k) for u, v in zip((208, 252, 112), (96, 168, 16)))
            img[y, x] = (*col, 255)
    return img


def make_drawn():
    path, addr, count = pit.FIRMWARES['s75v40']
    fs = pit.Flash(path)
    S = pit.sgold_pit(fs, addr, count)
    s75 = lambda j: pit.safe_decode(fs, *S[j])  # noqa: E731
    pics = {}
    # 485 (phone with vibration waves): the S75 phone of 568 with blue waves as on EL71
    img = np.zeros((14, 14, 4), np.uint8)
    part(s75(568), 1, 0, 8, 14, img, 0, 0)
    paint(img, WAVES, 0, 2, GREEN)
    pics[485] = img
    # 516 (data import, arrow into a box): the S75 document of 535 with a green arrow pointing into it
    img = np.zeros((14, 14, 4), np.uint8)
    part(s75(535), 2, 1, 12, 14, img, 4, 1)
    paint(img, ARROW_RIGHT, 0, 4, GREEN)
    pics[516] = img
    # 517 (divert to the voice mailbox): a green bent arrow over the S75 voice mail symbol of 1620
    img = np.zeros((14, 14, 4), np.uint8)
    part(s75(1620), 2, 4, 16, 11, img, 0, 7)
    paint(img, ARROW_BENT, 1, 0, GREEN)
    pics[517] = img
    # 598 (vibration alert): S75 589 is 18 px wide with 3 empty columns; 15 px fit the 16 px EL71 slot
    pics[598] = s75(589)[:, 1:16].copy()
    # 378/379 (copy arrows) and 1646 (ball and clock): the S75 pictures (417, 418, 1701) are 18 px wide,
    # the EL71 slots 16
    pics[378], pics[379], pics[1646] = narrow(s75(417), 16), narrow(s75(418), 16), narrow(s75(1701), 16)
    # 303 (two heads and a card; header picture, 18x14 as the S75 headers): two S75 411 heads and the
    # list of S75 413
    img = np.zeros((14, 18, 4), np.uint8)
    part(s75(411), 0, 2, 8, 10, img, 0, 0)
    part(s75(411), 0, 2, 9, 13, img, 4, 3)
    part(s75(413), 7, 2, 14, 12, img, 11, 2)
    pics[303] = img
    # 345 (green dot, Online status): 14x14 as the S75 status pictures, lit from the top left
    pics[345] = green_dot()
    # 302 (Contacts header): the S68 book (S68 342; S75 342 is a phone)
    p68, a68, n68 = pit.FIRMWARES['s68v52']
    f68 = pit.Flash(p68)
    pics[302] = pit.safe_decode(f68, *pit.sgold_pit(f68, a68, n68)[342])
    out = os.path.join(ICONS, 'drawn')
    os.makedirs(out, exist_ok=True)
    for i, img in pics.items():
        save(img, os.path.join(out, f'{i:04d}.png'))
    print(f'wrote {len(pics)} pictures to {os.path.relpath(out, ROOT)}')


def sheet(name, rows, path):
    """The set's pictures at 1:1 next to the scaled EL71 picture they replace."""
    from PIL import ImageDraw
    d = os.path.join(ICONS, name)
    ids = [i for i in range(*rows) if os.path.exists(os.path.join(d, f'{i:04d}.png'))]
    pics = [(i, Image.open(os.path.join(ICONS, 'el71-scaled', f'{i:04d}.png')).convert('RGBA'),
             Image.open(os.path.join(d, f'{i:04d}.png')).convert('RGBA')) for i in ids]
    cols = 6
    cw = min(300, max(28 + a.width + b.width for _, a, b in pics) + 8)
    ys = [0]
    for r in range(0, len(pics), cols):
        ys.append(ys[-1] + max(12, max(max(a.height, b.height) for _, a, b in pics[r:r + cols])) + 3)
    c = Image.new('RGB', (cols * cw, ys[-1]), (255, 255, 255))
    dr = ImageDraw.Draw(c)
    for k, (i, a, b) in enumerate(pics):
        x, y = (k % cols) * cw, ys[k // cols]
        dr.rectangle((x, y, x + cw - 2, ys[k // cols + 1] - 2), outline=(220, 220, 220))
        dr.text((x + 1, y), str(i), fill=(0, 0, 0))
        c.paste(a, (x + 26, y), a)
        c.paste(b, (x + 28 + a.width, y), b)
    c.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['el71-scaled', 's75v40', 'drawn', 'sheet'])
    ap.add_argument('set', nargs='?')
    ap.add_argument('--min-sim', type=float, default=0.6)
    ap.add_argument('--rows', default='0:2000')
    ap.add_argument('--out', default=os.path.join(ROOT, 'tmp', 'sheet.png'))
    a = ap.parse_args()
    if a.cmd == 'el71-scaled':
        make_scaled()
    elif a.cmd == 's75v40':
        make_s75(a.min_sim)
    elif a.cmd == 'drawn':
        make_drawn()
    else:
        sheet(a.set, tuple(map(int, a.rows.split(':'))), a.out)


if __name__ == '__main__':
    main()
