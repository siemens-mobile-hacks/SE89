# Themes in phone memory, and DeepBlue removed

Files: `ffs/Data/Themes/SE89 <name>.sdt` for Siemens Mobile, Butterflies, Grid, Sunset and
DeepBlue, made by `tools/gen_themes.py`; `ffs/delete.txt`, which lists `/Data/Themes/DeepBlue.sdt`.

**Where they go:** `0:\Themes\` on the phone (drive 0: is the Data drive, FFS_0), shown in
My stuff > Themes. Delete `0:\Themes\DeepBlue.sdt` there and copy the five .sdt files in with a file
manager or OBEX. `tools/build.py` does both for `build/SE89.bin` (`--no-ffs` leaves them out): it runs
`gen_themes.py`, then `tools/ffs.mjs install`, which first deletes the files `ffs/delete.txt` lists
(one path per line, `#` comments; a path the flash does not have is skipped, as on the EL71 2022
flash) and then writes every file under `ffs/Data`, `ffs/Cache` and `ffs/Config`. They are files and
not patches because a file's place in the flash changes whenever the filesystem is written.

**Why:** SE89 only accepts 132x176 themes (`doc/patches/20_themes_132x176.md`). The EL71 default
theme DeepBlue (1.3 MB, 240x320) that SE89_initial.bin keeps in `0:\Themes` cannot be previewed or
activated ("File corrupt. Operation failed!"). S68 ships its four themes in phone memory, so SE89
ships those, converted, plus a 132x176 version of DeepBlue. Activating a theme copies its pictures to
`0:\ActiveTheme\Slot0` (and its wallpaper, animations and sounds to `0:\Pictures` and `0:\Sounds`), so
the active theme does not depend on the .sdt file: deleting DeepBlue.sdt changes nothing else, and
`build.py --theme` activates a theme from the emulated memory card as before.

**Not in git, made at build time:** the .sdt files (3.7 MB together) are made from the fullflashes the
build already needs, like `build/SE89.bin`, and are listed in `.gitignore`:

| theme | source | conversion |
|---|---|---|
| SE89 Siemens Mobile, Butterflies, Grid, Sunset | `0:\Themes\<name>.sdt` of `S68v52_en.bin` | 132x176, repacked: model EL71_2, statusbar pictures, body and popup backgrounds at the 132x116 main area, EL71 feedback icons |
| SE89 DeepBlue | `0:\Themes\DeepBlue.sdt` of `SE89_initial.bin` | 240x320, every picture redrawn at 132x176 sizes, then repacked as above |

`gen_themes.py` (about 7 s) gives the same bytes for the same input, and a change to
`tools/make_theme.py` reaches the next build without a step to forget. The theme title (shown in
"Activate theme?") stays the original one, the file name has "SE89 " in front. The S68 themes are
the same as the copies in `themes/` used for testing so far, except that the feedback popup keeps its
98-row frame (cut, not scaled; `themes/` predates that) and colour 21 of SkinScheme.col keeps its S68
value (see `doc/patches/20_themes_132x176.md`: the firmware does not read it).

The theme the phone starts with, "Standard" in Settings > Themes, is not one of these files: it is
the set of pictures in `2:\Default`, converted the same way (`doc/files/builtin_theme.md`).

## SE89 DeepBlue: how the 240x320 pictures are converted

`make_theme.py` converts a theme whose "Resolution:" is 240x320 (`from_240x320`) before repacking it.
Every picture gets the size the S75 themes use, the backgrounds the size of the SE89 main area:

| resource | EL71 | SE89 | how |
|---|---|---|---|
| headline, bottom (softkey) bars | 240x32 | 132x22 | 2 px top line -> 1 px, the flat rest stretched |
| statusbar | 240x24 | 132x16 | dropped and made from the headline as for 132x176 themes (the icon bar draws the headline anyway) |
| body | 240x232 | 132x116 | 2 px top line -> 1 px; the photo keeps its aspect ratio and is cut |
| tab body | 240x232 | 132x116 | dark tab strip 31 -> 20 rows (the tab height), its line 1 px below it, photo cut |
| options popup | 240x232 | 132x116 | lines 1 px, title strip 32 -> 19 rows (with its lines the 21 rows of the popup title, 38..58), body photo cut, bottom line |
| feedback popup | 240x232 | 132x116 | the frame inside the transparent margin -> a 98-row frame (as S68/S75), side margins scaled, photo cut |
| selection bars | 232x32/64/96, 32x32 | 120x18/36/54, 18x18 | 2 px white/pale edges -> 1 px, flat fill stretched |
| tabs | 40x32 | 20x20 | edges 1 px (unselected: transparent top and bottom rows kept) |
| quick access / search field | 220x32 | 120x20 | edges 1 px; the magnifier keeps its aspect ratio |
| progress bar | 212x26 | 116x15 | scaled (horizontal gradient) |
| wallpaper | 240x320 | 132x176 | scaled (same aspect ratio) |
| thumbnail | 58x58 | 36x36 | scaled |
| preview animation | 128x128 | 64x64 | every frame scaled |
| switch on/off, net search, screensaver | 240x320 | 132x176 | every frame scaled |
| wait / PIN animation | 44x145, 58x154 | 24x80, 30x80 | fit into the 32x80 icon box of the wait popup (the PIN screen was not checked) |
| feedback icons | (EL71 defaults) | 32x85 | EL71 defaults from the flash at 55 %, as for the S68 themes |

Lines are found on the middle row and column of a picture (runs of 1-4 pixels of a colour that
differs from the inside) or as rows of one colour that stand out from the rows next to them, and
are averaged with a box filter so that they stay sharp; the rest is scaled with Lanczos. SkinScheme.col
and the sounds are unchanged: the EL71 colours already fit the pictures (list, calendar, scrollbar
and popup text look as on the EL71).
