# 65_side_keys.vkp: S68 side keys as EL71 music and volume keys

| address | old | new | S68 key (emulator name, matrix) | what it does now |
|---|---|---|---|---|
| A0808AA8 | 14 | 0E | right rocker, lower (`kp_subtract`, [1,10]) | volume down |
| A0808AB0 | 15 | 0D | right rocker, upper (`kp_add`, [2,10]) | volume up |
| A0808AB8 | 0D | 11 | left side, top (`f8`, mic/dictaphone key, [3,10]) | music key: show/hide the media player |
| A0808AC0 | 0E | 1D | left side, bottom (`f7`, PTT key, [4,10]) | play/pause |

User request (2026-12-10): left top shows/hides the player instead of starting the dictaphone,
left bottom is play/pause, and volume is on the right rocker as on S68. The keys work
everywhere (in menus and with the player hidden), not only at idle.

**How the keypad is read:** the keypad driver reads the three port registers (A04B7940) and sends
every pressed bit as a (port, mask) pair. A04B66B8 turns it into a key code with a table of
`{~mask, key code}` entries: the 17 keypad keys, then the 5 port-0 keys at +A0, then the 5 port-2
keys at +C8. A04B91E0 chooses the table by hardware id. SE89's fixed id
([el71v45_no_gpio_hwid_read](el71v45_no_gpio_hwid_read.md)) selects id 28, table A08089D4
(read from RAM A8D86F34 in the emulator). The patch changes 4 key codes of its port-2 part
(A0808A9C, bits 1..4 = matrix [1..4,10]). The default table (A08088DC, ids 20/24/2E) is not used
and is not changed.

**Why it was wrong before:** EL71 puts volume up/down (0D/0E) at [3,10]/[4,10] and its camera and
PTT keys (14/15) at [1,10]/[2,10]. On S68, [3,10]/[4,10] are the two left keys, so inside apps
volume was on the left and the right rocker sent camera/PTT codes. The S68 `fak.pd` only
hid this at idle, by giving those codes the S68 applications.

**The new codes** are EL71's own music keys, [1,6] -> 11 and [2,6] -> 1D in the same table. They
are not wired on S68. The firmware handles them globally: the music key opens the media player
from idle or any menu and hides it again (it keeps playing in the background). Play/pause
starts the last track and pauses or resumes it, also when the player is hidden.

**Goes with fak.pd:** at idle, key codes still go through the fast access keys. 11 is the right
joker, 1D the left joker, 0D SIDEKEY1 and 0E SIDEKEY2. The `fak.pd` in `ffs/` takes EL71's lines
for these (right joker NAT_MEDIA_PLAYER, left joker NAT_MEDIA_PLAYLAST, SIDEKEY1/2 volume up/down).
See [fak.pd](../files/fak.md). Without the file, at idle the right rocker opens the dictaphone,
the music key opens the browser and play/pause opens the player without playing.

**Lost:** no key starts the dictaphone any more (Organiser > Dictat.machine, or assign it to a
digit in Settings > Shortcuts). The assignable fast-dial side key that SE89 had on [4,10]
(the S68 PTT position) is gone too.

**Checked** in pmb887x-emu (`--device siemens-s68`, fresh build, `screenshots/se89_side_keys.png`):
- At idle, left top opens Music and a second press goes back to idle. In the main menu it opens
  the player too.
- Left bottom starts the last track in the player, and a second press pauses it. Pressed in
  Messages with the player hidden, it paused the track (0:34, unchanged when reopened).
- In the player, the right rocker upper adds a volume bar and the lower one removes it.
