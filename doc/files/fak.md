# fak.pd: key assignments and one-key hints as on S68

File: `ffs/Config/Default/PD/fak.pd`. It is the EL71 file with the S68 key assignments, and is now
byte for byte the same as S68v52's `fak.pd` (see below).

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
| `FAK_KEY_LEFTJOKER_SHORT` | NAT_MEDIA_PLAYLAST | NAT_MEDIA_PLAYER, plus `FLAG_HIDDEN_IN_MENU=0` |
| `FAK_KEY_RIGHTJOKER_SHORT` | NAT_MEDIA_PLAYER | NAT_INT_BROWSER |
| `FAK_KEY_SIDEKEY1..4_*` | see below | the S68 lines |

Every other line is the same in both files, so the result equals the S68 file.

**Why:** S68 has no camera and no torch: with the EL71 file, joystick left at idle and the camera
side key showed "An error occurred!", and the right softkey opened My menu instead of the main menu.

**Side keys.** Both firmwares number the four side keys the same way; the EL71 keypad wiring
differs from the S68 one, which is why the EL71 assignments landed on the wrong S68 keys. Tested
in pmb887x-emu (`--device siemens-s68`) by giving each SIDEKEYn a different application in a test
file, on SE89 and on S68v52 (emulator key name, S68 board key and matrix position):

| S68 key (emulator) | S68v52 | SE89 | EL71 file on SE89 | SE89 now (S68 file) |
|---|---|---|---|---|
| volume up (`kp_add`, [2,10]) | SIDEKEY3 | SIDEKEY3 | change-assignment dialog ("Please set number...") | volume up |
| volume down (`kp_subtract`, [1,10]) | SIDEKEY4 | SIDEKEY4 | camera ("An error occurred!"), hold: torch | volume down |
| dictaphone (`f8`, board name CAMERA, [3,10]) | SIDEKEY1 | SIDEKEY1 | volume up | Dictat. machine |
| `f7` (board name PTT, [4,10]) | no key event | SIDEKEY2 | volume down | fast dialling key (Settings > Shortcuts > Fast dialling key; "Please set number via shortcuts settings" while it is empty) |

So the S68 SIDEKEY lines are taken unchanged: SIDEKEY1 dictaphone, SIDEKEY2 the assignable fast
dialling key, SIDEKEY3 volume up, SIDEKEY4 volume down, with no camera or torch entry. S68v52 ignores
matrix position [4,10] (short and long press, also with an application assigned to SIDEKEY2), so the
S68 probably has no key there; on SE89 it would be the fast dialling key.

**One-key hints:** when a single digit, `*` or `#` is typed at idle, S68 and S75 show what holding
the key does under the number ("*: Swit. off tones", "#: Key lock", "0: Enter +", "1: Voice mailbox").
The dialer (A0665010) shows the hint only when `SHOW_FUNCTION` is set (A05AAB7C reads it); S68v52
ships `SHOW_FUNCTION=1`, EL71 ships 0. The hint row itself is placed by the dialer hint RECT in
`01_layout_rects.vkp` (EL71 y 255..281 was below the screen).

Checked on a fresh build: the idle right softkey opens the main menu, joystick left opens a new SMS,
5 and 6 type the digit (holding them does nothing), the "1: Voice mailbox" hint shows, Settings >
Shortcuts lists Right = Main menu, Left = New SMS, Key 5/6 = <Empty>, and the side keys behave as
above (`screenshots/se89_fak_keys.png`).
