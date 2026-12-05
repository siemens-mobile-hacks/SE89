#!/usr/bin/env python3
"""Make the 132x176 built-in theme ("Standard"): ffs/Config/Default/<picture>.

  gen_builtin_theme.py [--out DIR] [--flash SE89_initial.bin]

The theme the phone comes with is not a .sdt file: its pictures, colours and sounds are files in
2:\\Default (FFS /Config/Default), which the firmware falls back to for every theme resource the
active theme does not set (GetDefaultResource, A06B5F4C), and which Settings > Themes offers as
"Standard". In EL71v45 they are 240x320. They are converted with tools/make_theme.py like a 240x320
.sdt (from_240x320): the files are put into a .sdt under the resource names their key IDs stand for
(Registry_GetDefaultResourceNameFromDefine, A06B4CC0), converted, and taken out again under their
own names. Only the pictures change; ColorControls.col and the sounds stay as they are.
InsertSimAnimation.gif, which themes do not have, is scaled like the feedback icons (55 %).

The files are committed (same bytes for the same input); tools/build.py runs this before it
installs ffs/, so a change shows up in git status. See doc/files/builtin_theme.md.
"""
import argparse
import io
import os
import re
import subprocess
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_theme  # noqa: E402

ROOT = make_theme.ROOT
# 2:\Default file -> .sdt resource name
RESOURCES = {
    'HeadlineFullscreenBgImage.png': 'background_picture_headline_fullscreen',
    'HeadlineStandardBgImage.png': 'background_picture_headline_default',
    'BodyStandardBgImage.png': 'background_picture_body_default',
    'BodyTabBgImage.png': 'background_picture_body_tab',
    'BottomFullscreenBgImage.png': 'background_picture_bottom_fullscreen',
    'BottomStandardBgImage.png': 'background_picture_bottom_default',
    'PopupFeedbackBgImage.png': 'background_picture_feedback_popup',
    'PopupOptionsBgImage.png': 'background_picture_options_popup',
    'Selection1LineBgImage.png': 'background_picture_selection_list',
    'Selection2LineBgImage.png': 'background_picture_selection_2lines',
    'Selection3LineBgImage.png': 'background_picture_selection_3lines',
    'SelectionIconOnlyBgImage.png': 'background_picture_selection_icon',
    'PopupSearchLineBgImage.png': 'background_picture_searchfield_popup',
    'PopupQuickAccessFieldBgImage.png': 'background_picture_quickaccessfield_popup',
    'ProgressStatusbarImage.png': 'progressbar',
    'TabSelectedBgImage.png': 'tabulator_background_selected',
    'TabUnselectedBgImage.png': 'tabulator_background_unselected',
    'StatusbarStandard.png': 'statusbar_standard',
    'StatusbarFullscreen.png': 'statusbar_fullscreen',
    'Wallpaper.jpg': 'idle_wallpaper',
    'StartupAnimation.gif': 'switch_on_animation',
    'ShutdownAnimation.gif': 'switch_off_animation',
    'NetsearchAnimation.gif': 'netsearch_animation',
    'Screensaver.gif': 'screensaver_image',
    'WaitAnimation.gif': 'wait_animation',
    'PinInputAnimation.gif': 'pin_input_animation',
}
# made by make_theme.convert: from the headline, and the feedback icons from 2:\Default of --flash
MADE = {
    'statusbar_standard': 'StatusbarStandard.png',
    'statusbar_fullscreen': 'StatusbarFullscreen.png',
    **{f'feedback_icon_{k}': f'{k.capitalize()}FeedbackIcon.png'
       for k in ('hint', 'negative', 'positive', 'question', 'warning')},
}
INSERT_SIM = 'InsertSimAnimation.gif'


def read(flash, name, tmp):
    out = os.path.join(tmp, name)
    subprocess.run(['node', os.path.join(ROOT, 'tools', 'ffs.mjs'), 'read', flash, f'/Config/Default/{name}', out],
                   check=True)
    return open(out, 'rb').read()


def convert(flash):
    """{2:\\Default file name: new data} for every picture of the built-in theme."""
    with tempfile.TemporaryDirectory() as tmp:
        files = {name: read(flash, name, tmp) for name in RESOURCES}
        insert_sim = read(flash, INSERT_SIM, tmp)
    res = ''.join(f'\t<res name="{r}"\tsrc="{n}"/>\n' for n, r in RESOURCES.items())
    cfg = ('<?xml version="1.0"?>\n<package>\n\t<summary>\n\t\t<txt name="Title:"\tcontent="Standard"/>\n'
           '\t\t<txt name="Resolution:"\tcontent="240x320 pixel"/>\n\t</summary>\n'
           f'<format type="theme" version="1.1">\n{res}</format>\n</package>\n')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        z.writestr('config.spc', cfg)
        for n, data in files.items():
            z.writestr(n, data)
    sdt = zipfile.ZipFile(io.BytesIO(make_theme.convert(buf.getvalue(), flash)))
    new_cfg = sdt.read('config.spc').decode('utf-8')
    out = {}
    for r, src in re.findall(r'<res name="([^"]+)"\s+src="([^"]+)"', new_cfg):
        out[MADE.get(r, src)] = sdt.read(src)
    w, h = make_theme.load(insert_sim).size
    out[INSERT_SIM] = make_theme.gif(insert_sim, (round(w * 0.55), round(h * 0.55)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(ROOT, 'ffs', 'Config', 'Default'))
    ap.add_argument('--flash', default=os.path.join(ROOT, 'SE89_initial.bin'))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    total_old = total_new = 0
    with tempfile.TemporaryDirectory() as tmp:
        for name, data in sorted(convert(a.flash).items()):
            old = len(read(a.flash, name, tmp))
            total_old, total_new = total_old + old, total_new + len(data)
            open(os.path.join(a.out, name), 'wb').write(data)
    print(f'wrote {len(os.listdir(a.out))} files to {os.path.relpath(a.out, ROOT)}: '
          f'{total_new} bytes, {total_old} before ({total_old - total_new} less)')


if __name__ == '__main__':
    main()
