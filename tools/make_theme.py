#!/usr/bin/env python3
"""Repack a 132x176 (S68/S75) .sdt theme so ES89 accepts it.

  make_theme.py <in.sdt> <out.sdt> [--ib 16]

The EL71 firmware refuses a theme unless config.spc lists model EL71_2 and has the mandatory
statusbar_standard / statusbar_fullscreen resources, which 132x176 themes do not have. They are
made from the top of the headline image, icon-bar high. The firmware also needs
patches/20_themes_132x176.vkp to accept the 132x176 resolution.
"""
import argparse
import io
import re
import subprocess
import zipfile


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('dst')
    ap.add_argument('--ib', type=int, default=16, help='icon bar height')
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
    files['config.spc'] = cfg.encode('utf-8')

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(files):
            z.writestr(n, files[n])
    open(a.dst, 'wb').write(buf.getvalue())
    print(f'wrote {a.dst}')


if __name__ == '__main__':
    main()
