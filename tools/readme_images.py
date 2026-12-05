#!/usr/bin/env python3
"""Make the README images in doc/images from emulator screenshots.

  readme_images.py [--se89 FLASH] [--no-capture] [--prefix NAME]

  doc/images/compare.png  the screens in COMPARE on SE89_initial.bin (EL71 on S68 hardware, before
  doc/images/compare2.png the patches), on SE89 and on S68v52_en.bin: rows of three shots, GROUPS
                          groups of rows side by side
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
PHONES = [('EL71 unpatched', 'initial'), ('SE89', 'se89'), ('S68', 's68')]
COMPARE = {
    'compare.png': [
        ('idle', 'idle'), ('menu', 'main menu'), ('dialer', 'dialer'), ('messages', 'Messages'),
        ('sms', 'SMS editor'), ('options', 'Options menu'), ('symbols', 'symbol table'),
        ('query', 'query: save the draft?'),
    ],
    'compare2.png': [
        ('contact', 'Contacts: new entry'), ('calendar', 'calendar month'), ('day', 'calendar day'),
        ('alarm', 'Alarm clock'), ('mystuff', 'My stuff'), ('player', 'Media player'),
        ('settings', 'Settings'), ('themes', 'Settings > Themes'),
    ],
}
GROUPS = 2
TOUR = {
    'a01_idle': 'idle', 'a02_menu': 'main menu', 'a03_messages': 'Messages', 'a04_contacts': 'Contacts',
    'a05_organiser': 'Organiser', 'a06_calendar': 'calendar', 'a07_mystuff': 'My stuff',
    'a08_dialer': 'dialer', 'a09_settings': 'Settings', 'a10_themes': 'Themes',
    'b02_idle': 'Siemens Mobile: idle', 'b03_menu': 'Siemens Mobile: menu',
    'b04_messages': 'Siemens Mobile: Messages', 'c02_idle': 'DeepBlue: idle', 'c04_settings': 'DeepBlue: Settings',
}


def label(text, width, height, out, pointsize):
    subprocess.run(['convert', '-size', f'{width}x{height}', '-gravity', 'center', '-pointsize',
                    str(pointsize), f'label:{text}', out], check=True)


def compare(image, screens):
    """Rows of three shots (one per phone) under a caption, GROUPS column groups side by side."""
    work = os.path.join(SHOTS, 'montage')
    os.makedirs(work, exist_ok=True)
    head = os.path.join(work, 'head.png')
    labels = []
    for i, (text, _) in enumerate(PHONES):
        labels.append(os.path.join(work, f'head{i}.png'))
        label(text, 136, 20, labels[-1], 12)
    subprocess.run(['convert', *labels, '+append', head], check=True)
    rows = []
    for shot, caption in screens:
        files = [os.path.join(SHOTS, name, shot + '.png') for _, name in PHONES]
        missing = [f for f in files if not os.path.exists(f)]
        if missing:
            sys.exit(f'missing shot {os.path.relpath(missing[0], ROOT)}')
        row = os.path.join(work, f'row_{shot}.png')
        cap = os.path.join(work, f'cap_{shot}.png')
        label(caption, 408, 16, cap, 11)
        subprocess.run(['montage', *files, '-tile', '3x', '-geometry', '+2+2', row], check=True)
        subprocess.run(['convert', cap, row, '-append', row], check=True)
        rows.append(row)
    per = -(-len(rows) // GROUPS)
    groups = []
    for g in range(GROUPS):
        out = os.path.join(work, f'group{g}.png')
        subprocess.run(['convert', head, *rows[g * per:(g + 1) * per], '-append', out], check=True)
        if g:
            groups.append('xc:white[24x1]')
        groups.append(out)
    subprocess.run(['convert', '-background', 'white', *groups, '+append', os.path.join(OUT, image)],
                   check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--se89', default=os.path.join(ROOT, 'build', 'SE89.bin'))
    ap.add_argument('--no-capture', action='store_true', help='only montage the shots of the last run')
    ap.add_argument('--prefix', default='readme', help='emulator instance name prefix')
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
            [sys.executable, os.path.join(ROOT, 'tools', 'emu.py'), 'capture', f'{a.prefix}_{name}', flash,
             os.path.join(ROOT, 'tools', 'scripts', script), outdir], stdout=subprocess.DEVNULL))
    if any(p.wait() for p in procs):
        sys.exit('a capture failed')

    os.makedirs(OUT, exist_ok=True)
    for image, screens in COMPARE.items():
        compare(image, screens)

    args = []
    for shot, caption in TOUR.items():
        args += ['-label', caption, os.path.join(SHOTS, 'tour', shot + '.png')]
    subprocess.run(['montage', '-pointsize', '10', *args, '-tile', '5x', '-geometry', '+2+2',
                    os.path.join(OUT, 'tour.png')], check=True)
    for f in (*COMPARE, 'tour.png'):
        p = os.path.join(OUT, f)
        print(f'wrote {os.path.relpath(p, ROOT)} ({os.path.getsize(p) // 1024} KB)')


if __name__ == '__main__':
    main()
