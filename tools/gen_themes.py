#!/usr/bin/env python3
"""Make the themes SE89 ships in phone memory: ffs/Data/Themes/SE89 <name>.sdt.

  gen_themes.py [--out DIR]

The four S68 themes come from S68v52_en.bin (0:\\Themes), DeepBlue, the EL71 default theme, from
SE89_initial.bin. Each is converted by tools/make_theme.py. The .sdt files are not in git (they are
made from the flashes, like build/SE89.bin); tools/build.py runs this before it installs ffs/.
See doc/files/themes.md.
"""
import argparse
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_theme  # noqa: E402

ROOT = make_theme.ROOT
THEMES = [
    ('S68v52_en.bin', 'Siemens Mobile'),
    ('S68v52_en.bin', 'Butterflies'),
    ('S68v52_en.bin', 'Grid'),
    ('S68v52_en.bin', 'Sunset'),
    ('SE89_initial.bin', 'DeepBlue'),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(ROOT, 'ffs', 'Data', 'Themes'))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    flash = os.path.join(ROOT, 'SE89_initial.bin')
    with tempfile.TemporaryDirectory() as tmp:
        for src, name in THEMES:
            sdt = os.path.join(tmp, f'{name}.sdt')
            subprocess.run(['node', os.path.join(ROOT, 'tools', 'ffs.mjs'), 'read', os.path.join(ROOT, src),
                            f'/Data/Themes/{name}.sdt', sdt], check=True)
            out = os.path.join(a.out, f'SE89 {name}.sdt')
            open(out, 'wb').write(make_theme.convert(open(sdt, 'rb').read(), flash))
            print(f'wrote {os.path.relpath(out, ROOT)}')


if __name__ == '__main__':
    main()
