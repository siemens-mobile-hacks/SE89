#!/usr/bin/env python3
"""Build an SE89 fullflash with sieflasher.

  build.py [--base se89|el71|el71-2022] [--out FILE] [--upto NN] [--only NN,NN...] [--no-optional]
           [--theme T.sdt]
  build.py --release DIR

  se89 (default): SE89_initial.bin + patches/NN_*.vkp                 -> build/SE89.bin
  el71:           EL71v45.bin + the 3 initial patches + NN_*.vkp       -> build/SE89_from_v45.bin
  el71-2022:      EL71_2022-01-29_22-45-49.bin + the same              -> build/SE89_2022.bin

Patches with "optional" in the name (90_optional_erase_free_space: old font and picture data -> FF)
are applied too; --no-optional leaves them out.

Then the files ffs/delete.txt lists are deleted from the flash's filesystem and every file under
ffs/ is copied into it (tools/ffs.mjs; ffs/Config/x is 2:\\x on the phone). These are files, not
patches: where a file sits in the flash changes whenever the filesystem is written. The themes in
ffs/Data/Themes are made first by tools/gen_themes.py. --no-ffs leaves all of this out.

Without --theme the built-in "Standard" theme (2:\\Default, shrunk to 132x176 by
tools/gen_builtin_theme.py) is active: that is the SE89 default.

--theme (optional) boots the patched flash in the emulator, activates the theme from its phone-memory
copy (0:\\Themes, so it must be one of the files ffs/Data/Themes installs) with
tools/scripts/activate_theme.txt and keeps the flash the phone saved. A theme activated from a memory card that is then gone stays listed twice in Settings >
Themes, and the active entry cannot be previewed.

--release DIR builds no flash: it makes the generated files (themes, built-in theme) and writes what
README.md's manual install needs into DIR and DIR.zip: README.md, doc/, patches/ (the 3 initial
patches, the numbered ones and the optional one) and ffs/ (delete.txt, Data, Config).
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIEFLASHER = os.environ.get('SIEFLASHER', '/workspace/sieflasher/cli/dist/index.js')
INITIAL = [
    'patches/el71v45_fixes_for_s68_hardware.vkp',
    'patches/el71v45_no_gpio_hwid_read.vkp',
    'patches/el71v45_set_L2F50333T_instead_JBT6K71_by_default.vkp',
]
BASES = {
    'se89': ('SE89_initial.bin', [], 'build/SE89.bin'),
    'el71': ('EL71v45.bin', INITIAL, 'build/SE89_from_v45.bin'),
    'el71-2022': ('EL71_2022-01-29_22-45-49.bin', INITIAL, 'build/SE89_2022.bin'),
}


def activate_theme(flash, theme):
    installed = sorted(os.path.basename(p) for p in glob.glob(os.path.join(ROOT, 'ffs', 'Data', 'Themes', '*.sdt')))
    if os.path.basename(theme) not in installed:
        sys.exit(f'--theme must be one of the themes installed from ffs/Data/Themes: {", ".join(installed)}')
    # Settings > Themes lists the active theme ("Standard" on a new flash) first, then the files of
    # 0:\Themes by name
    downs = ' '.join(['down'] * (1 + installed.index(os.path.basename(theme))))
    script = os.path.join(ROOT, 'tmp', 'activate_theme.txt')
    os.makedirs(os.path.dirname(script), exist_ok=True)
    template = open(os.path.join(ROOT, 'tools', 'scripts', 'activate_theme.txt')).read()
    open(script, 'w').write(template.replace('{downs}', downs))
    emu = [sys.executable, os.path.join(ROOT, 'tools', 'emu.py')]
    name = 'build_theme'
    subprocess.run(emu + ['start', name, flash, '--', '--rw'], check=True, stdout=subprocess.DEVNULL)
    try:
        subprocess.run(emu + ['script', name, script, os.path.join(ROOT, 'tmp', 'build_theme_shots')],
                       check=True, stdout=subprocess.DEVNULL)
    finally:
        subprocess.run(emu + ['stop', name], stdout=subprocess.DEVNULL)
    shutil.copy(os.path.join(ROOT, 'build', 'run', name, os.path.basename(flash)), flash)
    print(f'activated theme {os.path.basename(theme)}')


def make_ffs_files():
    for gen in ('gen_themes.py', 'gen_builtin_theme.py'):
        r = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', gen)], capture_output=True, text=True)
        if r.returncode != 0:
            sys.stdout.write(r.stdout + r.stderr)
            return f'making the themes ({gen})'
    return None


def release(out):
    err = make_ffs_files()
    if err:
        sys.exit(f'release failed {err}')
    out = os.path.abspath(out)
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(os.path.join(out, 'patches'))
    for p in INITIAL + sorted(glob.glob(os.path.join('patches', '[0-9][0-9]_*.vkp'), root_dir=ROOT)):
        shutil.copy(os.path.join(ROOT, p), os.path.join(out, 'patches'))
    shutil.copytree(os.path.join(ROOT, 'ffs'), os.path.join(out, 'ffs'))
    shutil.copytree(os.path.join(ROOT, 'doc'), os.path.join(out, 'doc'))
    shutil.copy(os.path.join(ROOT, 'README.md'), out)
    zipped = shutil.make_archive(out, 'zip', os.path.dirname(out), os.path.basename(out))
    print(f'wrote {out} and {zipped}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='se89', choices=BASES)
    ap.add_argument('--out')
    ap.add_argument('--upto', type=int)
    ap.add_argument('--only', help='comma-separated patch numbers')
    ap.add_argument('--no-optional', action='store_true', help='leave out the NN_optional_*.vkp patches')
    ap.add_argument('--theme', help='.sdt theme to activate in the built flash')
    ap.add_argument('--no-ffs', action='store_true', help='do not copy ffs/ into the flash')
    ap.add_argument('--release', metavar='DIR', help='write the manual install package to DIR and DIR.zip')
    a = ap.parse_args()
    if a.release:
        return release(a.release)

    src, initial, default_out = BASES[a.base]
    out = os.path.abspath(a.out or os.path.join(ROOT, default_out))
    patches = sorted(glob.glob(os.path.join(ROOT, 'patches', '[0-9][0-9]_*.vkp')))
    if a.upto is not None:
        patches = [p for p in patches if int(os.path.basename(p)[:2]) <= a.upto]
    if a.only:
        keep = {int(n) for n in a.only.split(',')}
        patches = [p for p in patches if int(os.path.basename(p)[:2]) in keep]
    if a.no_optional:
        patches = [p for p in patches if '_optional_' not in os.path.basename(p)]
    patches = [os.path.join(ROOT, p) for p in initial] + patches

    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = out + '.tmp'
    shutil.copy(os.path.join(ROOT, src), tmp)
    for p in patches:
        # No --yes and no terminal: sieflasher cancels instead of force-writing mismatching data.
        r = subprocess.run(['node', SIEFLASHER, 'apply', '--file', tmp, '--no-history', p],
                           capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if r.returncode != 0:
            sys.stdout.write(r.stdout + r.stderr)
            os.unlink(tmp)
            sys.exit(f'build failed at {os.path.relpath(p, ROOT)}')
        print(r.stdout.strip().split('\n')[-1])
    if not a.no_ffs and os.path.isdir(os.path.join(ROOT, 'ffs')):
        err = make_ffs_files()
        if err:
            os.unlink(tmp)
            sys.exit(f'build failed {err}')
        r = subprocess.run(['node', os.path.join(ROOT, 'tools', 'ffs.mjs'), 'install', tmp, os.path.join(ROOT, 'ffs')],
                           capture_output=True, text=True)
        if r.returncode != 0:
            sys.stdout.write(r.stdout + r.stderr)
            os.unlink(tmp)
            sys.exit('build failed copying ffs/')
        print(r.stdout.strip())
    if a.theme:
        activate_theme(tmp, a.theme)
    os.replace(tmp, out)
    for esn in (os.path.join(ROOT, src + '.esn'), os.path.join(ROOT, 'SE89.bin.esn')):
        if os.path.exists(esn):
            shutil.copy(esn, out + '.esn')
            break
    print(f'wrote {os.path.relpath(out, ROOT)}')


if __name__ == '__main__':
    main()
