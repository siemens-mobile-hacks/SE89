#!/usr/bin/env python3
"""Repack a 132x176 (S68/S75) theme, or convert a 240x320 (EL71) one, so SE89 accepts it.

  make_theme.py <in.sdt> <out.sdt> [--ib 16] [--flash SE89_initial.bin]

The EL71 firmware refuses a theme unless config.spc lists model EL71_2 and has the mandatory
statusbar_standard / statusbar_fullscreen resources, which 132x176 themes do not have. They are
made from the top of the headline image, icon-bar high. The firmware also needs
patches/20_themes_132x176.vkp to accept the 132x176 resolution.

The body and popup backgrounds fill the main area (EL71: 240x232 between the 56 px header and the
32 px softkey bar). 132x176 themes have them 132x132; they are scaled to the SE89 main area
height, 176 - softkey bar - header - icon bar, because the firmware centres popups on that size.
The tab body background keeps its top 20 rows (the tab strip and its underline) unscaled, the options
popup background its top 21 rows (the title strip and its line, POPUP_TITLE).
The feedback popup background is not scaled but cut to that height in the middle: its frame (98 rows
on S68/S75) sits between empty rows, and scaled it was too short for five lines of text. If the cut
rows are not empty (transparent or one colour) it is scaled like the others. Its transparent margins
are then filled with the colour inside the frame (feedback_panel), so that message, query and wait
popups cover the main area as on S68 instead of showing strips of the screen behind them.

A 240x320 theme ("Resolution: 240x320 pixel") is converted first (from_240x320): every picture is
redrawn at the size the S75 themes use, or at the main area size for the body and popup backgrounds.
Lines and frames of 1 to 4 pixels stay lines of 1 or 2 pixels, flat bars are stretched, and photos
keep their aspect ratio and are cut to size. See doc/patches/20_themes_132x176.md.

The feedback icons, which 132x176 themes do not have, are the EL71 defaults from --flash, scaled.
A white progress bar track (theme colour 38) is made light grey (progress_track).
"""
import argparse
import io
import os
import re
import subprocess
import tempfile
import zipfile
import zlib

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = 132
# rows of the options popup title at the top of the popup background: the popup is drawn from the main
# area top and its title RECT ends 21 rows lower (S68 22..42, SE89 38..58)
POPUP_TITLE = 21
# theme colour of the empty progress bar track (see progress_track) and its replacement
PROGRESS_TRACK = 38
LIGHT_GREY = (214, 214, 214)
LANCZOS, BOX = Image.Resampling.LANCZOS, Image.Resampling.BOX
# ImageMagick output without its date chunks, so that the same input gives the same file
PNG_OUT = ['-define', 'png:exclude-chunks=date,time', 'png:-']


def empty_margins(png, h):
    """True if the rows a centred crop to height h removes are each transparent or one colour."""
    im = Image.open(io.BytesIO(png)).convert('RGBA')
    cut = im.height - h
    if cut < 0:
        return False
    rows = list(range(cut // 2)) + list(range(im.height - (cut - cut // 2), im.height))
    ext = [im.crop((0, y, im.width, y + 1)).getextrema() for y in rows]
    return all(e[3][1] == 0 or all(lo == hi for lo, hi in e) for e in ext)


# --- 240x320 -> 132x176 -------------------------------------------------------------------------

def load(data):
    return Image.open(io.BytesIO(data)).convert('RGBA')


def png(im):
    buf = io.BytesIO()
    if im.getextrema()[3][0] == 255:
        im = im.convert('RGB')
    im.save(buf, 'PNG', optimize=True)
    return buf.getvalue()


def resize(im, size, fx=LANCZOS, fy=LANCZOS):
    """Resize with premultiplied alpha, horizontally with fx and vertically with fy."""
    w, h = size
    if im.size == (w, h):
        return im
    im = im.convert('RGBa')
    if im.width != w:
        im = im.resize((w, im.height), fx)
    if im.height != h:
        im = im.resize((w, h), fy)
    return im.convert('RGBA')


def cover(im, size, anchor=0.5):
    """Scale to fill size keeping the aspect ratio, cut the overhang (anchor 0 = keep the top/left)."""
    w, h = size
    s = max(w / im.width, h / im.height)
    sw, sh = max(w, round(im.width * s)), max(h, round(im.height * s))
    im = resize(im, (sw, sh))
    x, y = round((sw - w) * anchor), round((sh - h) * anchor)
    return im.crop((x, y, x + w, y + h))


def close(a, b, tol=24):
    return sum(abs(p - q) for p, q in zip(a, b)) <= tol


def border_runs(line, inner):
    """Runs of similar pixels from the start of line until the interior colour, at most 4 pixels."""
    runs, i = [], 0
    while i < min(4, len(line) // 3) and not close(line[i], inner):
        j = i + 1
        while j < len(line) and j - i < 4 and close(line[j], line[i]):
            j += 1
        runs.append(j - i)
        i = j
    return runs if sum(runs) <= 4 else []


def bands_resize(im, xs, ys, mx, my, interior):
    """Cut im into a grid of bands (src_len, dst_len) and resize every cell on its own. The border
    bands (all but band mx / my) are averaged with a box filter; cell (mx, my) is resized by
    interior(cell, size)."""
    out = Image.new('RGBA', (sum(d for _, d in xs), sum(d for _, d in ys)))
    sy = dy = 0
    for iy, (ly, ty) in enumerate(ys):
        sx = dx = 0
        for ix, (lx, tx) in enumerate(xs):
            if lx and ly and tx and ty:
                cell = im.crop((sx, sy, sx + lx, sy + ly))
                if ix == mx and iy == my:
                    cell = interior(cell, (tx, ty))
                else:
                    cell = resize(cell, (tx, ty), LANCZOS if ix == mx else BOX, LANCZOS if iy == my else BOX)
                out.paste(cell, (dx, dy))
            sx, dx = sx + lx, dx + tx
        sy, dy = sy + ly, dy + ty
    return out


def line_len(n, scale):
    return max(1, round(n * scale))


def frame(im, size, interior=None):
    """A picture with lines along its edges: the lines (1-4 px, found on the middle row and
    column) become 1-2 px lines, the rest is stretched (flat bars) or given to interior."""
    w, h = size
    cx, cy = im.width // 2, im.height // 2
    inner = im.getpixel((cx, cy))
    col = [im.getpixel((cx, y)) for y in range(im.height)]
    row = [im.getpixel((x, cy)) for x in range(im.width)]
    sides = []
    for line, scale in ((row, w / im.width), (row[::-1], w / im.width), (col, h / im.height), (col[::-1], h / im.height)):
        sides.append([(n, line_len(n, scale)) for n in border_runs(line, inner)])
    left, right, top, bottom = sides

    def axis(a, b, src, dst):
        mid_src = src - sum(n for n, _ in a) - sum(n for n, _ in b)
        mid_dst = dst - sum(d for _, d in a) - sum(d for _, d in b)
        return a + [(mid_src, mid_dst)] + b[::-1]

    xs, ys = axis(left, right, im.width, w), axis(top, bottom, im.height, h)
    return bands_resize(im, xs, ys, len(left), len(top), interior or (lambda c, s: resize(c, s)))


def detail_interior(cell, size):
    """A flat field with a symbol (the search field's magnifier): the symbol keeps its aspect ratio."""
    fill = cell.getpixel((cell.width - 1, cell.height // 2))
    cols = [x for x in range(cell.width) if any(not close(cell.getpixel((x, y)), fill, 48) for y in range(cell.height))]
    if not cols:
        return resize(cell, size)
    w, h = size
    s = h / cell.height
    x0, x1 = cols[0], cols[-1] + 1
    a, b = round(x0 * s), round((x1 - x0) * s)
    xs = [(x0, a), (x1 - x0, b), (cell.width - x1, w - a - b)]
    out = Image.new('RGBA', size)
    sx = dx = 0
    for lx, tx in xs:
        out.paste(resize(cell.crop((sx, 0, sx + lx, cell.height)), (tx, h)), (dx, 0))
        sx, dx = sx + lx, dx + tx
    return out


def flat_rows(im, tol=24):
    """Row bands: (start, length, flat). Flat bands are the lines (1-4 rows of one colour that
    stands out from the rows next to them) and a flat strip at the top (the tab strip); the rows
    between them are picture bands."""
    def colour(y):
        lo, hi = zip(*im.crop((0, y, im.width, y + 1)).getextrema())
        return lo if sum(h - l for l, h in zip(lo, hi)) <= tol else None
    raw, y = [], 0
    while y < im.height:
        c = colour(y)
        j = y + 1
        while j < im.height and ((c is None and colour(j) is None) or (c is not None and colour(j) is not None and close(colour(j), c))):
            j += 1
        raw.append((y, j - y, c))
        y = j

    def stands_out(i):
        s, n, c = raw[i]
        near = [im.crop((0, r, im.width, r + 1)).resize((1, 1), BOX).getpixel((0, 0)) for r in (s - 1, s + n) if 0 <= r < im.height]
        return all(not close(c, p, 60) for p in near)
    bands = []
    for i, (s, n, c) in enumerate(raw):
        flat = c is not None and ((n <= 4 and stands_out(i)) or (i == 0 and n > 4))
        if not flat and bands and not bands[-1][2]:
            bands[-1] = (bands[-1][0], bands[-1][1] + n, False)
        else:
            bands.append((s, n, flat))
    return bands


def rows_layout(im, h, fixed):
    """Map the row bands of im to dst rows: lines (flat, <= 4 rows) to 1-2 rows, other bands
    proportionally; fixed = {band index: dst rows} overrides."""
    bands = flat_rows(im)
    s = h / im.height
    out = [fixed.get(i, line_len(n, s) if flat and n <= 4 else None) for i, (_, n, flat) in enumerate(bands)]
    rest = h - sum(d for d in out if d is not None)
    free = [i for i, d in enumerate(out) if d is None]
    total = sum(bands[i][1] for i in free)
    done = 0
    for k, i in enumerate(free):
        out[i] = rest - done if k == len(free) - 1 else round(bands[i][1] * rest / total)
        done += out[i]
    return bands, out


def stack_rows(im, bands, dst, w):
    """Draw every row band at its dst height: lines and flat bands stretched, pictures covered."""
    out = Image.new('RGBA', (w, sum(dst)))
    y = 0
    for (sy, n, flat), d in zip(bands, dst):
        if d:
            part = im.crop((0, sy, im.width, sy + n))
            out.paste(resize(part, (w, d), LANCZOS, BOX) if flat else cover(part, (w, d)), (0, y))
        y += d
    return out


def popup_options(im, h, title):
    """Lines, title strip, lines, body: the title strip gets the rows of the 132x176 popup title."""
    bands, dst = rows_layout(im, h, {})
    pics = [i for i, (_, _, flat) in enumerate(bands) if not flat]
    if len(pics) >= 2:
        bands, dst = rows_layout(im, h, {pics[0]: title})
    return stack_rows(im, bands, dst, W)


def body_tab(im, h, tab):
    """The tab strip (a flat band at the top, as tall as the 240x320 tabs) becomes the 132x176 tab
    height, its underline 1 row below it, the rest is the body picture."""
    bands = flat_rows(im)
    fixed = {}
    if bands and bands[0][2] and bands[0][1] > 4:
        fixed[0] = tab
        if len(bands) > 1 and bands[1][2] and bands[1][1] <= 4:
            fixed[1] = 1
    bands, dst = rows_layout(im, h, fixed)
    return stack_rows(im, bands, dst, W)


def popup_feedback(im, h, rows=98):
    """The frame inside the transparent margins becomes a frame of `rows` rows (as S68/S75), centred
    in h, with the side margins scaled."""
    box = im.getchannel('A').getbbox()
    if not box or box == (0, 0) + im.size:
        return cover(im, (W, h))
    margin = round(box[0] * W / im.width)
    fr = frame(im.crop(box), (W - 2 * margin, rows), lambda c, s: cover(c, s))
    out = Image.new('RGBA', (W, h))
    out.paste(fr, (margin, (h - rows) // 2))
    return out


def feedback_panel(data, size):
    """The feedback popup picture with the empty rows and columns around its frame filled with the
    median colour inside the frame, so that the popup covers the whole main area as on S68.

    The firmware draws the picture centred on the popup, over the main area, and shows the screen
    behind it through the transparent pixels: there the 9 rows above and below the frame cut the
    rows of the screen behind in half. Pictures without such margins, or of another size, are kept.
    """
    im = load(data)
    box = im.getchannel('A').getbbox()
    if im.size != size or not box or box == (0, 0) + im.size:
        return data
    # 4 px inside the box: past the frame lines
    inner = im.crop((box[0] + 4, box[1] + 4, box[2] - 4, box[3] - 4))
    px = sorted((p[:3] for p in inner.getdata() if p[3] == 255), key=sum)
    if not px:
        return data
    panel = Image.new('RGBA', im.size, px[len(px) // 2] + (255,))
    return png(Image.alpha_composite(panel, im))


def gif(data, size):
    """Every frame scaled (coalesced first, so each is whole), then optimised again into partial frames."""
    return subprocess.run(['convert', 'gif:-', '-coalesce', '-filter', 'Lanczos', '-resize', f'{size[0]}x{size[1]}!',
                           '-layers', 'Optimize', 'gif:-'], input=data, capture_output=True, check=True).stdout


def jpeg(data, size):
    buf = io.BytesIO()
    resize(load(data), size).convert('RGB').save(buf, 'JPEG', quality=92, subsampling=0)
    return buf.getvalue()


def from_240x320(files, cfg, main_h, tab, ib):
    """Convert the pictures of a 240x320 theme to 132x176; returns the new config.spc."""
    res = dict(re.findall(r'<res name="([^"]+)"\s+src="([^"]+)"', cfg))

    def fit(name, w, h):
        im = Image.open(io.BytesIO(files[res[name]]))
        f = min(w / im.width, h / im.height)
        return round(im.width * f), round(im.height * f)

    pics = {
        'background_picture_headline_default': lambda im: frame(im, (W, 22)),
        'background_picture_headline_fullscreen': lambda im: frame(im, (W, 22)),
        'background_picture_bottom_default': lambda im: frame(im, (W, 22)),
        'background_picture_bottom_fullscreen': lambda im: frame(im, (W, 22)),
        'background_picture_body_default': lambda im: stack_rows(im, *rows_layout(im, main_h, {}), W),
        'background_picture_body_tab': lambda im: body_tab(im, main_h, tab),
        'background_picture_options_popup': lambda im: popup_options(im, main_h, POPUP_TITLE - 2),
        'background_picture_feedback_popup': lambda im: popup_feedback(im, main_h),
        'background_picture_selection_list': lambda im: frame(im, (120, 18)),
        'background_picture_selection_2lines': lambda im: frame(im, (120, 36)),
        'background_picture_selection_3lines': lambda im: frame(im, (120, 54)),
        'background_picture_selection_icon': lambda im: frame(im, (18, 18)),
        'background_picture_quickaccessfield_popup': lambda im: frame(im, (120, 20), detail_interior),
        'background_picture_searchfield_popup': lambda im: frame(im, (120, 20), detail_interior),
        'tabulator_background_selected': lambda im: frame(im, (20, 20)),
        'tabulator_background_unselected': lambda im: frame(im, (20, 20)),
        'progressbar': lambda im: resize(im, (116, 15)),
    }
    for name, conv in pics.items():
        if name in res:
            files[res[name]] = png(conv(load(files[res[name]])))
    if 'idle_wallpaper' in res:
        files[res['idle_wallpaper']] = jpeg(files[res['idle_wallpaper']], (W, 176))
    if 'thumbnail_icon' in res:
        files[res['thumbnail_icon']] = jpeg(files[res['thumbnail_icon']], (36, 36))
    for name in ('switch_on_animation', 'switch_off_animation', 'netsearch_animation', 'screensaver_image'):
        if name in res and res[name].lower().endswith('.gif'):
            files[res[name]] = gif(files[res[name]], (W, 176))
    if 'preview_animation' in res:
        files[res['preview_animation']] = gif(files[res['preview_animation']], (64, 64))
    # the wait popup draws it in a 32x80 icon box (02_layout_code "Wait popup icon box"); the S68
    # themes have both animations 17x77, so the PIN one is fitted to the same box
    for name in ('wait_animation', 'pin_input_animation'):
        if name in res:
            files[res[name]] = gif(files[res[name]], fit(name, 32, 80))
    # The icon bar draws the top ib rows of the fullscreen headline (20_themes_132x176), the header the
    # standard one. Those rows get the theme's own statusbar, so that the line along the top of the
    # headline (DeepBlue: cyan) is drawn only at the header top, between it and the icon bar, as on EL71.
    hf = 'background_picture_headline_fullscreen'
    if 'statusbar_fullscreen' in res and hf in res:
        head = load(files[res[hf]])
        head.paste(frame(load(files[res['statusbar_fullscreen']]), (W, ib)), (0, 0))
        files[res[hf]] = png(head)
    # the statusbar pictures are made from the headline below, as for 132x176 themes
    for name in ('statusbar_standard', 'statusbar_fullscreen'):
        if name in res:
            del files[res[name]]
            cfg = re.sub(rf'\s*<res name="{name}"\s+src="[^"]+"/>', '', cfg)
    cfg = re.sub(r'(name="Resolution:"\s+content=")240x320', r'\g<1>132x176', cfg)
    cfg = re.sub(r'(<description\s+content=")240x320', r'\g<1>132x176', cfg)
    return cfg


# --- packing ------------------------------------------------------------------------------------

def feedback_icon(flash, kind):
    """The EL71 default feedback icon from the flash (2:\\Default), 55 % (58x154 -> 32x85)."""
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, 'icon.png')
        subprocess.run(['node', os.path.join(ROOT, 'tools', 'ffs.mjs'), 'read', flash,
                        f'/Config/Default/{kind.capitalize()}FeedbackIcon.png', src], check=True)
        return subprocess.run(['convert', src, '-resize', '55%', *PNG_OUT], capture_output=True, check=True).stdout


def progress_track(col):
    """SkinScheme.col with a white or near-white colour 38 made light grey.

    EL71 draws the empty part of the recorder/dictaphone progress bar (widget at A0A33C06, colours
    34/38/39/40) in colour 38 on the body; the S68 themes have it white, so on their white body the bar
    was invisible. The data after "Data" is 60 lines 'RRR GGG BBB AAA', its CRC32 is in the header."""
    text = col.decode('latin1')
    head, data = text.split('Data\n', 1)
    lines = data.split('\n')
    r, g, b, alpha = lines[PROGRESS_TRACK].split()
    if min(int(r), int(g), int(b)) < 230:
        return col
    lines[PROGRESS_TRACK] = '%03d %03d %03d %s' % (*LIGHT_GREY, alpha)
    data = '\n'.join(lines)
    head = re.sub(r'(CRC +)\d+', lambda m: m.group(1) + str(zlib.crc32(data.encode('latin1'))), head)
    return (head + 'Data\n' + data).encode('latin1')


def convert(data, flash, ib=16, hdr=22, sk=22, tab=20):
    """The .sdt data of a theme SE89 accepts."""
    zin = zipfile.ZipFile(io.BytesIO(data))
    files = {n: zin.read(n) for n in zin.namelist()}
    dates = {i.filename: i.date_time for i in zin.infolist()}
    cfg = files['config.spc'].decode('utf-8')
    if 'EL71_2' not in cfg:
        cfg = re.sub(r'(\t*)<model', r'\1<model\tcontent="EL71_2"/>\n\1<model', cfg, count=1)
    main_h = 176 - sk - hdr - ib
    big = re.search(r'name="Resolution:"\s+content="240x320', cfg) is not None
    if big:
        cfg = from_240x320(files, cfg, main_h, tab, ib)
    head = re.search(r'name="background_picture_headline_(?:fullscreen|default)"\s+src="([^"]+)"', cfg).group(1)
    bar = subprocess.run(['convert', 'png:-', '-crop', f'132x{ib}+0+0', '+repage', *PNG_OUT],
                         input=files[head], capture_output=True, check=True).stdout
    for res in ('statusbar_standard', 'statusbar_fullscreen'):
        if f'name="{res}"' not in cfg:
            cfg = cfg.replace('</format>', f'\t<res name="{res}"\tsrc="{res}.png"/>\n</format>')
            files[f'{res}.png'] = bar
    for res in ('background_picture_body_default', 'background_picture_body_tab',
                'background_picture_feedback_popup', 'background_picture_options_popup'):
        m = re.search(rf'name="{res}"\s+src="([^"]+)"', cfg)
        if not m or big:
            continue
        if res == 'background_picture_feedback_popup' and empty_margins(files[m.group(1)], main_h):
            # the frame is drawn into the middle ~98 rows between empty margins; scaled it was 86
            # rows and the text of five-line popups ran past it, so only the margins are cut
            cmd = ['convert', 'png:-', '-gravity', 'center', '-crop', f'132x{main_h}+0+0', '+repage', *PNG_OUT]
        elif res == 'background_picture_options_popup':
            # the title strip and its line are drawn into the top of the picture; scaled to 116 rows
            # they were 3 rows shorter than the popup title, so only the rest is scaled
            cmd = ['convert', 'png:-', '(', '-clone', '0', '-crop', f'132x{POPUP_TITLE}+0+0', '+repage', ')',
                   '(', '-clone', '0', '-crop', f'132x10000+0+{POPUP_TITLE}', '+repage',
                   '-resize', f'132x{main_h - POPUP_TITLE}!', ')', '-delete', '0', '-append', *PNG_OUT]
        elif res == 'background_picture_body_tab':
            # the tab strip and its underline are drawn into the top of the picture; scaling them
            # would move the underline above the bottom of the 20 px tabs, so only the rest is scaled
            cmd = ['convert', 'png:-', '(', '-clone', '0', '-crop', f'132x{tab}+0+0', '+repage', ')',
                   '(', '-clone', '0', '-crop', f'132x10000+0+{tab}', '+repage',
                   '-resize', f'132x{main_h - tab}!', ')', '-delete', '0', '-append', *PNG_OUT]
        else:
            cmd = ['convert', 'png:-', '-resize', f'132x{main_h}!', *PNG_OUT]
        files[m.group(1)] = subprocess.run(cmd, input=files[m.group(1)], capture_output=True, check=True).stdout
    m = re.search(r'name="background_picture_feedback_popup"\s+src="([^"]+)"', cfg)
    if m:
        files[m.group(1)] = feedback_panel(files[m.group(1)], (W, main_h))
    # 132x176 themes have no feedback icons; the firmware then uses the 58x154 EL71 defaults.
    for kind in ('hint', 'negative', 'positive', 'question', 'warning'):
        res = f'feedback_icon_{kind}'
        if f'name="{res}"' in cfg:
            continue
        files[f'{res}.png'] = feedback_icon(flash, kind)
        cfg = cfg.replace('</format>', f'\t<res name="{res}"\tsrc="{res}.png"/>\n</format>')
    m = re.search(r'name="text_colors"\s+src="([^"]+)"', cfg)
    if m:
        files[m.group(1)] = progress_track(files[m.group(1)])
    files['config.spc'] = cfg.encode('utf-8')

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(files):
            # the dates of the source theme, so that the same input gives the same file
            info = zipfile.ZipInfo(n, dates.get(n, dates['config.spc']))
            z.writestr(info, files[n], zipfile.ZIP_DEFLATED)
    return buf.getvalue()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('dst')
    ap.add_argument('--ib', type=int, default=16, help='icon bar height')
    ap.add_argument('--hdr', type=int, default=22, help='header height')
    ap.add_argument('--sk', type=int, default=22, help='softkey bar height')
    ap.add_argument('--tab', type=int, default=20, help='tab strip height at the top of the tab body background')
    ap.add_argument('--flash', default=os.path.join(ROOT, 'SE89_initial.bin'), help='flash with the EL71 feedback icons')
    a = ap.parse_args()
    out = convert(open(a.src, 'rb').read(), a.flash, a.ib, a.hdr, a.sk, a.tab)
    open(a.dst, 'wb').write(out)
    print(f'wrote {a.dst}')


if __name__ == '__main__':
    main()
