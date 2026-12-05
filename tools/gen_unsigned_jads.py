#!/usr/bin/env python3
"""DEPRECATED, no longer run: write unsigned copies of the preinstalled EL71 Java apps' .jad files to ffs/Data.

  gen_unsigned_jads.py

Since 2026-12-05 SE89 keeps the original signed jads: with the phone's date set to 2007 the
certificate is valid and the apps install as trusted (doc/files/java_apps.md). The unsigned jads are
no longer in ffs/ and build.py does not install them; this script is kept for reference only.

The jads in SE89_initial.bin are signed with the "Siemens_mobile / Manufacturer Application Services"
certificate, valid until 2014-02-20; the phone refuses to start them ("Installation failed.
Certificate expired!"). Without MIDlet-Certificate-* and MIDlet-Jar-RSA-SHA1 the apps install as
untrusted. Everything else is kept: MIDlet-Permissions must equal the jar manifest, otherwise the
phone says "Application incorrect!".

Download Assistant is left out: its manifest requires com.siemens.mp.drm.Content.read, which an
untrusted app cannot get ("Missing Java interface!"), so it fails unsigned (signed, with a 2007
date, it starts).
"""
import os
import subprocess
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPS = ['Games/Brick Challenge', 'Games/NY Nights', 'Applications/Blog2Go', 'Applications/PhotoEditor',
        'Applications/Mobipocket Reader']


def unsign(jad):
    nl = b'\r\n' if b'\r\n' in jad else b'\n'
    out, skip = [], False
    for line in jad.split(nl):
        if line.startswith(b' ') and skip:
            continue
        skip = line.startswith((b'MIDlet-Certificate-', b'MIDlet-Jar-RSA-SHA1'))
        if not skip:
            out.append(line)
    return nl.join(out)


def main():
    flash = os.path.join(ROOT, 'SE89_initial.bin')
    with tempfile.TemporaryDirectory() as tmp:
        for app in APPS:
            name = app.split('/')[-1]
            src = os.path.join(tmp, name + '.jad')
            subprocess.run(['node', os.path.join(ROOT, 'tools', 'ffs.mjs'), 'read', flash,
                            f'/Data/{app}/{name}.jad', src], check=True)
            dst = os.path.join(ROOT, 'ffs', 'Data', app, name + '.jad')
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, 'wb').write(unsign(open(src, 'rb').read()))
            print(f'wrote {os.path.relpath(dst, ROOT)}')


if __name__ == '__main__':
    main()
