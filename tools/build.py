#!/usr/bin/env python3
"""Build an ES89 fullflash with sieflasher.

  build.py [--base es89|el71|el71-2022] [--out FILE] [--upto NN] [--only NN,NN...]

  es89 (default): ES89_initial.bin + patches/NN_*.vkp                 -> build/ES89.bin
  el71:           EL71v45.bin + the 3 initial patches + NN_*.vkp       -> build/ES89_from_v45.bin
  el71-2022:      EL71_2022-01-29_22-45-49.bin + the same              -> build/ES89_2022.bin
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
    'es89': ('ES89_initial.bin', [], 'build/ES89.bin'),
    'el71': ('EL71v45.bin', INITIAL, 'build/ES89_from_v45.bin'),
    'el71-2022': ('EL71_2022-01-29_22-45-49.bin', INITIAL, 'build/ES89_2022.bin'),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='es89', choices=BASES)
    ap.add_argument('--out')
    ap.add_argument('--upto', type=int)
    ap.add_argument('--only', help='comma-separated patch numbers')
    a = ap.parse_args()

    src, initial, default_out = BASES[a.base]
    out = os.path.abspath(a.out or os.path.join(ROOT, default_out))
    patches = sorted(glob.glob(os.path.join(ROOT, 'patches', '[0-9][0-9]_*.vkp')))
    if a.upto is not None:
        patches = [p for p in patches if int(os.path.basename(p)[:2]) <= a.upto]
    if a.only:
        keep = {int(n) for n in a.only.split(',')}
        patches = [p for p in patches if int(os.path.basename(p)[:2]) in keep]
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
    os.replace(tmp, out)
    for esn in (os.path.join(ROOT, src + '.esn'), os.path.join(ROOT, 'ES89.bin.esn')):
        if os.path.exists(esn):
            shutil.copy(esn, out + '.esn')
            break
    print(f'wrote {os.path.relpath(out, ROOT)}')


if __name__ == '__main__':
    main()
