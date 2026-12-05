#!/usr/bin/env python3
r"""Write ffs/Config/japp/FlexMenu/flexmenu.properties: main menu grid positions for 132x176.

  gen_flexmenu.py [--ib 16] [--icons SETS]

The Java main menu (com/siemens/mp/app/flexmenu) reads its icon positions from
2:\japp\FlexMenu\flexmenu.properties (FFS_2, the Config drive). The EL71 values are for a 240x320
screen with the menu in y 56..287; they are mapped into the SE89 main area. The file is read from
SE89_initial.bin (tools/ffs.mjs) and written as a file to put on the phone, not as a patch: where a
file sits in the flash changes whenever the filesystem is written. tools/build.py installs ffs/ into
the built flash.

The selected icon is centred on the unselected one and kept inside the menu area, as on EL71
(84x84 over 70x50, y 56..288); the icon sizes are those of the --icons sets (tools/icons.py), so
the positions follow the main menu pictures in patches/40_pictures.vkp.
"""
import argparse
import os
import re
import subprocess
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import icons  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = '/Config/japp/FlexMenu/flexmenu.properties'
W, H, SK = 132, 176, 22
# EL71 pictures: MainMenu_MM_NotSelectedAlarmClock_I, MainMenu_MM_SelectedAlarmClock_A_01
UNSELECTED, SELECTED = 873, 886


def icon_size(sets, i):
    for d in sets:
        p = os.path.join(icons.ICONS, d, f'{i:04d}.png')
        if os.path.exists(p):
            return Image.open(p).size
    raise SystemExit(f'picture {i} is in none of {sets}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ib', type=int, default=16)
    ap.add_argument('--icons', default='s75v40,drawn,el71-scaled')
    a = ap.parse_args()
    sets = a.icons.split(',') + ['el71-scaled']
    uw, uh = icon_size(sets, UNSELECTED)
    sw, sh = icon_size(sets, SELECTED)
    orig = os.path.join(ROOT, 'tmp', 'flexmenu_initial.properties')
    os.makedirs(os.path.dirname(orig), exist_ok=True)
    subprocess.run(['node', os.path.join(ROOT, 'tools', 'ffs.mjs'), 'read', os.path.join(ROOT, 'SE89_initial.bin'),
                    FILE, orig], check=True)
    text = open(orig, 'rb').read()

    # the Java canvas starts below the icon bar, so positions are relative to y = ib
    top = 22
    def mx(x):
        return round(x * W / 240)

    def my(y):
        return round(top + (y - 56) * (H - SK - a.ib - top) / (288 - 56))

    menu = my(56), my(288)
    pos = {}
    notes = []

    def repl(m):
        key = m.group(1).decode()
        old = m.group(2).decode().split(',')
        if key.startswith('IconSelPos'):
            unsel = pos[key.replace('IconSelPos', 'IconPos')]
            if key == 'IconSelPosX':
                vals = [min(max(0, x + (uw - sw) // 2), W - sw) for x in unsel]
            else:
                vals = [min(max(menu[0], y + (uh - sh) // 2), menu[1] - sh) for y in unsel]
        else:
            f = mx if key == 'IconPosX' else my
            vals = pos[key] = [f(int(v)) for v in old]
        new = ','.join(map(str, vals))
        notes.append(f'{key}: {",".join(old)} -> {new}')
        return m.group(1) + b'=' + new.encode()

    out = re.sub(rb'(Icon\w+)=([0-9,]+)', repl, text)
    path = os.path.join(ROOT, 'ffs', 'Config', *FILE.split('/')[2:])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'wb').write(out)
    print(f'wrote {os.path.relpath(path, ROOT)} (icons {uw}x{uh}, selected {sw}x{sh}, {a.icons})')
    print('\n'.join(notes))


if __name__ == '__main__':
    main()
