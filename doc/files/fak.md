# fak.pd: one-key hints in the dialer

File: `ffs/Config/Default/PD/fak.pd`, the EL71 file with one line changed.

**Where it goes:** `2:\Default\PD\fak.pd` on the phone (drive 2: is the Config drive, FFS_2),
replacing the file there. Copy it with a file manager or OBEX (SiemensMobile/SieBrowser, web-tools),
then restart the phone. `tools/build.py` copies it into `build/SE89.bin` for the emulator
(`--no-ffs` leaves it out).

It is a file and not a `.vkp` patch because the place of a file in the flash is not fixed: it moves
whenever the filesystem is written (and differs between phones).

**What:** `fak.pd` holds the settings defaults of the fast access keys (SettingsAE): the application
of each key and softkey, and `SHOW_FUNCTION`. The line `000024:T:SHOW_FUNCTION=0` becomes
`000024:T:SHOW_FUNCTION=1` (same length, so the length prefix stays). Everything else is the EL71
file unchanged, including the EL71 key assignments.

**Why:** when a single digit, `*` or `#` is typed at idle, S68 and S75 show what holding the key does
under the number ("*: Swit. off tones", "#: Key lock", "0: Enter +", "1: Voice mailbox"). The dialer
(A0665010) shows the hint only when `SHOW_FUNCTION` is set (A05AAB7C reads it); S68v52 ships
`SHOW_FUNCTION=1` in its `fak.pd`, EL71 ships 0. The hint row itself is placed by the dialer hint
RECT in `01_layout_rects.vkp` (EL71 y 255..281 was below the screen).
