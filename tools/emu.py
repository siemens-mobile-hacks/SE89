#!/usr/bin/env python3
"""Headless pmb887x-emu driver for ES89.

  emu.py start <name> <fullflash> [--device D] [-- extra emulator args]
        boots a copy-on-run of <fullflash> in the background; state in build/run/<name>/
  emu.py stop <name>
  emu.py key <name> KEY[:hold_ms] ...      QEMU key names: f1/f2 softkeys, f3 green, f4 red,
                                           up/down/left/right, kp_enter (joystick), 0-9,
                                           kp_multiply (*), kp_divide (#), backspace (C)
  emu.py shot <name> <out.png>              screendump of the phone display
  emu.py wait <name> <seconds>
  emu.py script <name> <script> <outdir>    run a key script (tools/scripts/*.txt)
  emu.py capture <name> <fullflash> <script> <outdir> [--device D]   start + script + stop
  emu.py mon <name> <monitor command>

Default device is siemens-s68. The emulator never writes the given fullflash: it runs on a copy.
"""
import os
import shutil
import signal
import socket
import struct
import subprocess
import sys
import time
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMU = os.environ.get('PMB887X_EMU', '/workspace/pmb887x-emu/build-fresh/pmb887x-emu')


def rundir(name):
    return os.path.join(ROOT, 'build', 'run', name)


def monitor(name, line, timeout=10.0):
    sock_path = os.path.join(rundir(name), 'mon.sock')
    s = socket.socket(socket.AF_UNIX)
    s.settimeout(timeout)
    s.connect(sock_path)
    buf = b''
    while not buf.endswith(b'(qemu) '):
        buf += s.recv(65536)
    s.sendall((line + '\n').encode())
    buf = b''
    while not buf.endswith(b'(qemu) '):
        chunk = s.recv(65536)
        if not chunk:
            break
        buf += chunk
    s.close()
    return buf.decode(errors='replace')


def ppm_to_png(src, dst):
    data = open(src, 'rb').read()
    magic, w, h, maxval, rest = data.split(maxsplit=4)
    w, h = int(w), int(h)
    pix = data[len(data) - w * h * 3:]
    raw = b''.join(b'\0' + pix[y * w * 3:(y + 1) * w * 3] for y in range(h))

    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))

    png = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))
    open(dst, 'wb').write(png)


def start(name, flash, device='siemens-s68', extra=()):
    d = rundir(name)
    if os.path.exists(os.path.join(d, 'pid')):
        stop(name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    copy = os.path.join(d, os.path.basename(flash))
    shutil.copy(flash, copy)
    for esn in (flash + '.esn', os.path.join(ROOT, 'ES89.bin.esn')):
        if os.path.exists(esn):
            shutil.copy(esn, copy + '.esn')
            break
    sock_path = os.path.join(d, 'mon.sock')
    args = [EMU, '--device', device, '--fullflash', copy, '--headless',
            '--qemu-monitor', f'unix:{sock_path},server=on,wait=off']
    # emulator options (start with --) go before '--', the rest is passed to QEMU after it
    qemu, i = [], 0
    while i < len(extra):
        x = extra[i]
        if x.startswith('--'):
            args.append(x)
            if i + 1 < len(extra) and not extra[i + 1].startswith('-'):
                args.append(extra[i + 1])
                i += 1
        else:
            qemu.append(x)
        i += 1
    if qemu:
        args += ['--', *qemu]
    p = subprocess.Popen(args, stdout=open(os.path.join(d, 'emu.log'), 'w'), stderr=subprocess.STDOUT,
                         stdin=subprocess.DEVNULL, start_new_session=True)
    open(os.path.join(d, 'pid'), 'w').write(str(p.pid))
    for _ in range(200):
        if os.path.exists(sock_path):
            break
        if p.poll() is not None:
            sys.exit(f'emulator exited: see {d}/emu.log')
        time.sleep(0.05)
    print(f'started {name} pid {p.pid}')


def stop(name):
    pidf = os.path.join(rundir(name), 'pid')
    if not os.path.exists(pidf):
        return
    pid = int(open(pidf).read())
    try:
        monitor(name, 'quit', timeout=3)
    except OSError:
        pass
    for _ in range(50):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            break
        time.sleep(0.1)
    else:
        os.kill(pid, signal.SIGKILL)
    os.unlink(pidf)


def key(name, spec):
    k, _, hold = spec.partition(':')
    hold = int(hold or 120)
    monitor(name, f'sendkey {k} {hold}')
    time.sleep(hold / 1000 + 0.5)


def shot(name, out):
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    ppm = os.path.join(rundir(name), 'shot.ppm')
    if os.path.exists(ppm):
        os.unlink(ppm)
    monitor(name, f'screendump {ppm}')
    for _ in range(50):
        if os.path.exists(ppm) and os.path.getsize(ppm) > 0:
            break
        time.sleep(0.05)
    time.sleep(0.1)
    ppm_to_png(ppm, out)


def script(name, path, outdir):
    """Script lines: 'sleep S', 'key K[:ms] ...', 'shot NAME', '# comment'."""
    for raw in open(path):
        line = raw.split('#', 1)[0].strip()
        if not line:
            continue
        op, *rest = line.split()
        if op == 'sleep':
            time.sleep(float(rest[0]))
        elif op == 'key':
            for k in rest:
                key(name, k)
        elif op == 'shot':
            out = os.path.join(outdir, rest[0] + '.png')
            shot(name, out)
            print(f'shot {os.path.relpath(out, ROOT)}')
        else:
            sys.exit(f'{path}: bad line {raw!r}')


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    cmd, name, args = sys.argv[1], sys.argv[2], sys.argv[3:]
    if cmd == 'start':
        extra = []
        if '--' in args:
            i = args.index('--')
            args, extra = args[:i], args[i + 1:]
        device = 'siemens-s68'
        if '--device' in args:
            i = args.index('--device')
            device = args[i + 1]
            del args[i:i + 2]
        start(name, args[0], device, extra)
    elif cmd == 'stop':
        stop(name)
    elif cmd == 'key':
        for k in args:
            key(name, k)
    elif cmd == 'shot':
        shot(name, args[0])
    elif cmd == 'wait':
        time.sleep(float(args[0]))
    elif cmd == 'script':
        script(name, args[0], args[1])
    elif cmd == 'capture':
        # capture <name> <fullflash> <script> <outdir> [--device D]
        device = 'siemens-s68'
        if '--device' in args:
            i = args.index('--device')
            device = args[i + 1]
            del args[i:i + 2]
        start(name, args[0], device)
        try:
            script(name, args[1], args[2])
        finally:
            stop(name)
            shutil.rmtree(rundir(name), ignore_errors=True)
    elif cmd == 'mon':
        out = monitor(name, ' '.join(args))
        print('\n'.join(l for l in out.replace('\r', '').split('\n')
                        if l and '\x1b' not in l and not l.startswith('(qemu)')))
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
