#!/usr/bin/env python3
"""Icon source sets: icons/<set>/NNNN.png replaces EL71 picture NNNN (PIT index) in patches/40_pictures.vkp.

  icons.py el71-scaled           EL71 pictures scaled by 132/240 (16 px status icons by 16/24)
  icons.py s75v40 [--min-sim S]  S75v40 pictures paired with EL71 ones, plus sources.csv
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
    ap.add_argument('cmd', choices=['el71-scaled', 's75v40', 'sheet'])
    ap.add_argument('set', nargs='?')
    ap.add_argument('--min-sim', type=float, default=0.6)
    ap.add_argument('--rows', default='0:2000')
    ap.add_argument('--out', default=os.path.join(ROOT, 'tmp', 'sheet.png'))
    a = ap.parse_args()
    if a.cmd == 'el71-scaled':
        make_scaled()
    elif a.cmd == 's75v40':
        make_s75(a.min_sim)
    else:
        sheet(a.set, tuple(map(int, a.rows.split(':'))), a.out)


if __name__ == '__main__':
    main()
