#!/usr/bin/env python3
"""Repack a 132x176 (S68/S75) .sdt theme so SE89 accepts it.

  make_theme.py <in.sdt> <out.sdt> [--ib 16]

The EL71 firmware refuses a theme unless config.spc lists model EL71_2 and has the mandatory
statusbar_standard / statusbar_fullscreen resources, which 132x176 themes do not have. They are
made from the top of the headline image, icon-bar high. The firmware also needs
patches/20_themes_132x176.vkp to accept the 132x176 resolution.

The body and popup backgrounds fill the main area (EL71: 240x232 between the 56 px header and the
32 px softkey bar). 132x176 themes have them 132x132; they are scaled to the SE89 main area
height, 176 - softkey bar - header - icon bar, because the firmware centres popups on that size.
The tab body background keeps its top 20 rows (the tab strip and its underline) unscaled.
The feedback popup background is not scaled but cut to that height in the middle: its frame (98 rows
on S68/S75) sits between empty rows, and scaled it was too short for five lines of text. If the cut
rows are not empty (transparent or one colour) it is scaled like the others.
"""
import argparse
import io
import os
import re
import subprocess
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def empty_margins(png, h):
    """True if the rows a centred crop to height h removes are each transparent or one colour."""
    from PIL import Image
    im = Image.open(io.BytesIO(png)).convert('RGBA')
    cut = im.height - h
    if cut < 0:
        return False
    rows = list(range(cut // 2)) + list(range(im.height - (cut - cut // 2), im.height))
    ext = [im.crop((0, y, im.width, y + 1)).getextrema() for y in rows]
    return all(e[3][1] == 0 or all(lo == hi for lo, hi in e) for e in ext)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('dst')
    ap.add_argument('--ib', type=int, default=16, help='icon bar height')
    ap.add_argument('--hdr', type=int, default=22, help='header height')
    ap.add_argument('--sk', type=int, default=22, help='softkey bar height')
    ap.add_argument('--tab', type=int, default=20, help='tab strip height at the top of the tab body background')
    a = ap.parse_args()

    zin = zipfile.ZipFile(a.src)
    files = {n: zin.read(n) for n in zin.namelist()}
    cfg = files['config.spc'].decode('utf-8')
    if 'EL71_2' not in cfg:
        cfg = re.sub(r'(\t*)<model', r'\1<model\tcontent="EL71_2"/>\n\1<model', cfg, count=1)
    head = re.search(r'name="background_picture_headline_(?:fullscreen|default)"\s+src="([^"]+)"', cfg).group(1)
    bar = subprocess.run(['convert', 'png:-', '-crop', f'132x{a.ib}+0+0', '+repage', 'png:-'],
                         input=files[head], capture_output=True, check=True).stdout
    for res in ('statusbar_standard', 'statusbar_fullscreen'):
        if f'name="{res}"' not in cfg:
            cfg = cfg.replace('</format>', f'\t<res name="{res}"\tsrc="{res}.png"/>\n</format>')
            files[f'{res}.png'] = bar
    main_h = 176 - a.sk - a.hdr - a.ib
    for res in ('background_picture_body_default', 'background_picture_body_tab',
                'background_picture_feedback_popup', 'background_picture_options_popup'):
        m = re.search(rf'name="{res}"\s+src="([^"]+)"', cfg)
        if not m:
            continue
        if res == 'background_picture_feedback_popup' and empty_margins(files[m.group(1)], main_h):
            # the frame is drawn into the middle ~98 rows between empty margins; scaled it was 86
            # rows and the text of five-line popups ran past it, so only the margins are cut
            cmd = ['convert', 'png:-', '-gravity', 'center', '-crop', f'132x{main_h}+0+0', '+repage', 'png:-']
        elif res == 'background_picture_body_tab':
            # the tab strip and its underline are drawn into the top of the picture; scaling them
            # would move the underline above the bottom of the 20 px tabs, so only the rest is scaled
            cmd = ['convert', 'png:-', '(', '-clone', '0', '-crop', f'132x{a.tab}+0+0', '+repage', ')',
                   '(', '-clone', '0', '-crop', f'132x10000+0+{a.tab}', '+repage',
                   '-resize', f'132x{main_h - a.tab}!', ')', '-delete', '0', '-append', 'png:-']
        else:
            cmd = ['convert', 'png:-', '-resize', f'132x{main_h}!', 'png:-']
        files[m.group(1)] = subprocess.run(cmd, input=files[m.group(1)], capture_output=True, check=True).stdout
    # 132x176 themes have no feedback icons; the firmware then uses the 58x154 EL71 defaults.
    for kind in ('hint', 'negative', 'positive', 'question', 'warning'):
        res = f'feedback_icon_{kind}'
        if f'name="{res}"' in cfg:
            continue
        src = os.path.join(ROOT, 'tmp', 'el71_fs', 'FFS_2', 'Default', f'{kind.capitalize()}FeedbackIcon.png')
        files[f'{res}.png'] = subprocess.run(
            ['convert', src, '-resize', '55%', 'png:-'], capture_output=True, check=True).stdout
        cfg = cfg.replace('</format>', f'\t<res name="{res}"\tsrc="{res}.png"/>\n</format>')
    files['config.spc'] = cfg.encode('utf-8')

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(files):
            z.writestr(n, files[n])
    open(a.dst, 'wb').write(buf.getvalue())
    print(f'wrote {a.dst}')


if __name__ == '__main__':
    main()
