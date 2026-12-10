# fak.pd: key assignments and one-key hints as on S68, EL71 music and side keys

File: `ffs/Config/Default/PD/fak.pd`. It is the EL71 file with the S68 key assignments, except the
jokers and side keys. Those keep EL71's lines, because
[65_side_keys](../patches/65_side_keys.md) makes the S68 side keys send EL71's music and volume key
codes (see below).

**Where it goes:** `2:\Default\PD\fak.pd` on the phone (drive 2: is the Config drive, FFS_2),
replacing the file there. Copy it with a file manager or OBEX (SiemensMobile/SieBrowser, web-tools),
then restart the phone. `tools/build.py` copies it into `build/SE89.bin` for the emulator
(`--no-ffs` leaves it out).

It is a file and not a `.vkp` patch because the place of a file in the flash is not fixed: it moves
whenever the filesystem is written (and differs between phones).

**What:** `fak.pd` holds the settings defaults of the fast access keys (SettingsAE, Settings >
Shortcuts): the application of each key and softkey (short and long press), their flags, and
`SHOW_FUNCTION`. Each line is `NNNNNN:T:KEY=VALUE`, where `NNNNNN` is the length of the whole line
(prefix included, CR LF not counted); lines end with CR LF. A user's own assignments are stored
elsewhere and override these defaults, so a phone that already has changed shortcuts keeps them.

Changes from EL71 (user decisions 2026-12-04/05):

| key | EL71 | SE89 (= S68) |
|---|---|---|
| `SHOW_FUNCTION` | 0 | 1 |
| `FAK_KEY_RSK_SHORT` (idle right softkey) | NAT_MY_MENU | NAT_MAIN_MENU |
| `FAK_KEY_NAVILEFT_SHORT` (joystick left) | NAT_CAM_TAKE_PICT | NAT_MSG_CREATE_SMS |
| `FAK_KEY_5` (hold 5) | NAT_POCKET_LAMP | NO_APPLICATION |
| `FAK_KEY_6` (hold 6) | NAT_CAM_RECORD_VID | NO_APPLICATION |

Every other line is the same in both files. The jokers and SIDEKEY1..4 keep EL71's lines; from
2026-12-05 to 2026-12-10 they had the S68 ones too, and the file equalled S68v52's.

**Why:** S68 has no camera and no torch: with the EL71 file, joystick left at idle and the camera
side key showed "An error occurred!", and the right softkey opened My menu instead of the main menu.

**Side keys (history: before 65_side_keys).** Both firmwares number the four side keys the same way; the EL71 keypad wiring
differs from the S68 one, which is why the EL71 assignments landed on the wrong S68 keys. Tested
in pmb887x-emu (`--device siemens-s68`) by giving each SIDEKEYn a different application in a test
file, on SE89 and on S68v52 (emulator key name, S68 board key and matrix position):

| S68 key (emulator) | S68v52 | SE89 | EL71 file on SE89 | SE89 now (S68 file) |
|---|---|---|---|---|
| volume up (`kp_add`, [2,10]) | SIDEKEY3 | SIDEKEY3 | change-assignment dialog ("Please set number...") | volume up |
| volume down (`kp_subtract`, [1,10]) | SIDEKEY4 | SIDEKEY4 | camera ("An error occurred!"), hold: torch | volume down |
| dictaphone (`f8`, board name CAMERA, [3,10]) | SIDEKEY1 | SIDEKEY1 | volume up | Dictat. machine |
| `f7` (board name PTT, [4,10]) | no key event | SIDEKEY2 | volume down | fast dialling key (Settings > Shortcuts > Fast dialling key; "Please set number via shortcuts settings" while it is empty) |

So the S68 SIDEKEY lines were taken unchanged: SIDEKEY1 dictaphone, SIDEKEY2 the assignable fast
dialling key, SIDEKEY3 volume up, SIDEKEY4 volume down, with no camera or torch entry. S68v52 ignores
matrix position [4,10] (short and long press, also with an application assigned to SIDEKEY2). The
user's phone does have a key there: the PTT key, bottom of the left side, under the mic key.

**Side keys now (2026-12-10).** At the user's request, [65_side_keys](../patches/65_side_keys.md)
changes the key codes in the keypad table, so the side keys send EL71 codes. Left top (mic key)
sends the EL71 music key (fak: right joker), left bottom (PTT key) sends play/pause (left joker),
and the right rocker sends volume up/down (SIDEKEY1/SIDEKEY2). So the file takes EL71's lines
again:

| key | press | fak.pd line |
|---|---|---|
| left top | music | `FAK_KEY_RIGHTJOKER_SHORT` NAT_MEDIA_PLAYER |
| left bottom | play/pause | `FAK_KEY_LEFTJOKER_SHORT` NAT_MEDIA_PLAYLAST |
| right rocker up | volume up | `FAK_KEY_SIDEKEY1_SHORT` NAT_SYSTEM_VOL_UP |
| right rocker down | volume down | `FAK_KEY_SIDEKEY2_SHORT` NAT_SYSTEM_VOL_DOWN |

SIDEKEY3/SIDEKEY4 (EL71 fast dialling key, camera and torch) keep EL71's lines, but no S68 key
sends their codes any more. The fak.pd lines only matter at idle; elsewhere the firmware handles
the music, play/pause and volume codes itself. Phones that already have the old SE89 `fak.pd`
need the new file, or the right rocker opens the dictaphone at idle.

**One-key hints:** when a single digit, `*` or `#` is typed at idle, S68 and S75 show what holding
the key does under the number ("*: Swit. off tones", "#: Key lock", "0: Enter +", "1: Voice mailbox").
The dialer (A0665010) shows the hint only when `SHOW_FUNCTION` is set (A05AAB7C reads it); S68v52
ships `SHOW_FUNCTION=1`, EL71 ships 0. The hint row itself is placed by the dialer hint RECT in
`01_layout_rects.vkp` (EL71 y 255..281 was below the screen).

Checked on a fresh build: the idle right softkey opens the main menu, joystick left opens a new SMS,
5 and 6 type the digit (holding them does nothing), the "1: Voice mailbox" hint shows, Settings >
Shortcuts lists Right = Main menu, Left = New SMS, Key 5/6 = <Empty>, and the side keys behaved as in
the history table (`screenshots/se89_fak_keys.png`). The side keys with 65_side_keys:
`screenshots/se89_side_keys.png`.
