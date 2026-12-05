#!/usr/bin/env python3
"""Make the SE89 themes: ffs/Data/Themes/SE89 <name>.sdt (shipped in phone memory) and
build/themes/SE89 <name>.sdt (made, not shipped).

  gen_themes.py [--out DIR] [--extra DIR]

The S68 themes come from S68v52_en.bin (0:\\Themes), DeepBlue, the EL71 default theme, from
SE89_initial.bin. Each is converted by tools/make_theme.py. Only Siemens Mobile (the theme build.py
activates) and DeepBlue go to --out, which tools/build.py installs into the flash; Butterflies, Grid
and Sunset go to --extra, to be copied to a phone or memory card by hand. Any other .sdt in --out
(left from an earlier run) is deleted, so that build.py installs only the shipped ones. The .sdt
files are not in git (they are made from the flashes, like build/SE89.bin). See doc/files/themes.md.
"""
import argparse
import glob
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_theme  # noqa: E402

ROOT = make_theme.ROOT
# (flash, theme name, shipped in phone memory)
THEMES = [
    ('S68v52_en.bin', 'Siemens Mobile', True),
    ('S68v52_en.bin', 'Butterflies', False),
    ('S68v52_en.bin', 'Grid', False),
    ('S68v52_en.bin', 'Sunset', False),
    ('SE89_initial.bin', 'DeepBlue', True),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(ROOT, 'ffs', 'Data', 'Themes'))
    ap.add_argument('--extra', default=os.path.join(ROOT, 'build', 'themes'))
    a = ap.parse_args()
    shipped = {f'SE89 {name}.sdt' for _, name, ship in THEMES if ship}
    for d in (a.out, a.extra):
        os.makedirs(d, exist_ok=True)
    for old in glob.glob(os.path.join(a.out, '*.sdt')):
        if os.path.basename(old) not in shipped:
            os.unlink(old)
            print(f'deleted {os.path.relpath(old, ROOT)}')
    flash = os.path.join(ROOT, 'SE89_initial.bin')
    with tempfile.TemporaryDirectory() as tmp:
        for src, name, ship in THEMES:
            sdt = os.path.join(tmp, f'{name}.sdt')
            subprocess.run(['node', os.path.join(ROOT, 'tools', 'ffs.mjs'), 'read', os.path.join(ROOT, src),
                            f'/Data/Themes/{name}.sdt', sdt], check=True)
            out = os.path.join(a.out if ship else a.extra, f'SE89 {name}.sdt')
            open(out, 'wb').write(make_theme.convert(open(sdt, 'rb').read(), flash))
            print(f'wrote {os.path.relpath(out, ROOT)}')


if __name__ == '__main__':
    main()
