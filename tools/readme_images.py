#!/usr/bin/env python3
"""Make the README images in doc/images from emulator screenshots.

  readme_images.py [--se89 FLASH] [--no-capture]

  doc/images/compare.png  idle, main menu, Messages, calendar month and Settings on SE89_initial.bin
                          (EL71 on S68 hardware, before the patches), on SE89 and on S68v52_en.bin
  doc/images/tour.png     SE89 screens on the built-in Standard theme, then on SE89 Siemens Mobile and
                          SE89 DeepBlue (the tour activates them in Settings > Themes)

FLASH (default build/SE89.bin) must be a plain `tools/build.py` build, with Standard active. The
four emulators (tools/emu.py capture, siemens-s68) run at the same time, with the key scripts
tools/scripts/readme_el71.txt, readme_s68.txt and readme_tour.txt; ImageMagick's montage puts the
screenshots together. The shots stay in tmp/readme_images/; --no-capture montages them again.
"""
import argparse
import glob
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'doc', 'images')
SHOTS = os.path.join(ROOT, 'tmp', 'readme_images')
COMPARE = [('EL71 unpatched', 'initial'), ('SE89', 'se89'), ('S68', 's68')]
TOUR = {
    'a01_idle': 'idle', 'a02_menu': 'main menu', 'a03_messages': 'Messages', 'a04_contacts': 'Contacts',
    'a05_organiser': 'Organiser', 'a06_calendar': 'calendar', 'a07_mystuff': 'My stuff',
    'a08_dialer': 'dialer', 'a09_settings': 'Settings', 'a10_themes': 'Themes',
    'b02_idle': 'Siemens Mobile: idle', 'b03_menu': 'Siemens Mobile: menu',
    'b04_messages': 'Siemens Mobile: Messages', 'c02_idle': 'DeepBlue: idle', 'c04_settings': 'DeepBlue: Settings',
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--se89', default=os.path.join(ROOT, 'build', 'SE89.bin'))
    ap.add_argument('--no-capture', action='store_true', help='only montage the shots of the last run')
    a = ap.parse_args()
    runs = [
        ('initial', os.path.join(ROOT, 'SE89_initial.bin'), 'readme_el71.txt'),
        ('se89', a.se89, 'readme_el71.txt'),
        ('s68', os.path.join(ROOT, 'S68v52_en.bin'), 'readme_s68.txt'),
        ('tour', a.se89, 'readme_tour.txt'),
    ]
    procs = []
    for name, flash, script in [] if a.no_capture else runs:
        outdir = os.path.join(SHOTS, name)
        for old in glob.glob(os.path.join(outdir, '*.png')):
            os.unlink(old)
        procs.append(subprocess.Popen(
            [sys.executable, os.path.join(ROOT, 'tools', 'emu.py'), 'capture', f'readme_{name}', flash,
             os.path.join(ROOT, 'tools', 'scripts', script), outdir], stdout=subprocess.DEVNULL))
    if any(p.wait() for p in procs):
        sys.exit('a capture failed')

    os.makedirs(OUT, exist_ok=True)
    cols = []
    for label, name in COMPARE:
        col = os.path.join(SHOTS, f'col_{name}.png')
        shots = sorted(glob.glob(os.path.join(SHOTS, name, '[1-9]_*.png')))
        subprocess.run(['montage', *shots, '-tile', '1x', '-geometry', '+2+2', col], check=True)
        subprocess.run(['convert', '-size', '136x20', '-gravity', 'center', '-pointsize', '12',
                        f'label:{label}', col, '-append', col], check=True)
        cols.append(col)
    subprocess.run(['convert', *cols, '+append', os.path.join(OUT, 'compare.png')], check=True)

    args = []
    for shot, label in TOUR.items():
        args += ['-label', label, os.path.join(SHOTS, 'tour', shot + '.png')]
    subprocess.run(['montage', '-pointsize', '10', *args, '-tile', '5x', '-geometry', '+2+2',
                    os.path.join(OUT, 'tour.png')], check=True)
    for f in ('compare.png', 'tour.png'):
        p = os.path.join(OUT, f)
        print(f'wrote {os.path.relpath(p, ROOT)} ({os.path.getsize(p) // 1024} KB)')


if __name__ == '__main__':
    main()
