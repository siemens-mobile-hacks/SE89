# Themes in phone memory, and DeepBlue removed

Files: `ffs/Data/Themes/SE89 Siemens Mobile.sdt` and `ffs/Data/Themes/SE89 DeepBlue.sdt`, made by
`tools/gen_themes.py`; `ffs/delete.txt`, which lists `/Data/Themes/DeepBlue.sdt`. `gen_themes.py`
also makes `build/themes/SE89 Butterflies.sdt`, `SE89 Grid.sdt` and `SE89 Sunset.sdt`, which are not
installed.

**Where they go:** `0:\Themes\` on the phone (drive 0: is the Data drive, FFS_0), shown in
My stuff > Themes. Delete `0:\Themes\DeepBlue.sdt` there and copy the two .sdt files in with a file
manager or OBEX. `tools/build.py` does both for `build/SE89.bin` (`--no-ffs` leaves them out): it runs
`gen_themes.py`, then `tools/ffs.mjs install`, which first deletes the files `ffs/delete.txt` lists
(one path per line, `#` comments; a path the flash does not have is skipped, as on the EL71 2022
flash) and then writes every file under `ffs/Data`, `ffs/Cache` and `ffs/Config`. They are files and
not patches because a file's place in the flash changes whenever the filesystem is written.
`gen_themes.py` deletes any other .sdt in `ffs/Data/Themes` (so that copies from older runs, or
from a theme no longer shipped, are not installed). The three other themes can be copied to
`0:\Themes` or to a memory card's `Themes` folder by hand.

**Why:** SE89 only accepts 132x176 themes (`doc/patches/20_themes_132x176.md`). The EL71 default
theme DeepBlue (1.3 MB, 240x320) that SE89_initial.bin keeps in `0:\Themes` cannot be previewed or
activated ("File corrupt. Operation failed!"). SE89 ships S68's Siemens Mobile, converted, and a
132x176 version of DeepBlue, the EL71 theme. Butterflies, Grid and Sunset
(2.4 MB together) are left out because drive 0: is small: after the build My stuff > Options >
Drive info shows 5.72 MB free of 17.57 MB (3.26 MB with all five themes installed). Activating a
theme copies its pictures to
`0:\ActiveTheme\Slot0` (and its wallpaper, animations and sounds to `0:\Pictures` and `0:\Sounds`), so
the active theme does not depend on the .sdt file: deleting DeepBlue.sdt changes nothing else.

**The active theme after the build** is the built-in "Standard" theme (EL71's own look, shrunk to
132x176, [builtin_theme](builtin_theme.md)): user decision 2026-12-05. A plain `build.py` leaves it
active, and the SE89 themes are in Settings > Themes to choose from.

**Activating another theme in the build (optional).** `build.py --theme "ffs/Data/Themes/SE89 Siemens Mobile.sdt"`
boots the built flash once and activates the theme from its phone-memory copy,
`0:\Themes\SE89 Siemens Mobile.sdt`, with `tools/scripts/activate_theme.txt`: Settings > Themes,
which on a new flash lists "Standard" (active) first and then the files of `0:\Themes` by name, the
theme, Preview, Activate. The theme must be one of the files in `ffs/Data/Themes`. The phone
remembers the file the theme was activated from: build.py used to activate it from an emulated
memory card that was gone afterwards, and Settings > Themes then listed "SE89 Siemens Mobile" twice
(the file and the active entry, with "Standard" below a separator) and the active entry could not be
previewed ("Please wait", then back to the list) until another theme was activated. Now the list
has one entry per theme, the active one previews, stays active after a reboot and switching to
another theme and back works (checked on a new build).

**Generated, and committed:** the shipped .sdt files (1.3 MB; the other three, 2.4 MB, go to
`build/themes`, which is not in git) are made from the fullflashes the build already needs. They are generated but committed, so the repository has everything the manual install in README.md
needs; the output is the same bytes for the same input, and build.py regenerates them, so a change
shows up in `git status` and is committed with the change that caused it.
Sources:

| theme | source | conversion |
|---|---|---|
| SE89 Siemens Mobile, Butterflies, Grid, Sunset | `0:\Themes\<name>.sdt` of `S68v52_en.bin` | 132x176, repacked: model EL71_2, statusbar pictures, body and popup backgrounds at the 132x116 main area, EL71 feedback icons |
| SE89 DeepBlue | `0:\Themes\DeepBlue.sdt` of `SE89_initial.bin` | 240x320, every picture redrawn at 132x176 sizes, then repacked as above |

`gen_themes.py` (about 7 s) gives the same bytes for the same input, and a change to
`tools/make_theme.py` reaches the next build without a step to forget. The theme title (shown in
"Activate theme?") stays the original one, the file name has "SE89 " in front. The S68 themes are
the same as the copies in `themes/` used for testing so far, except that the feedback popup keeps its
98-row frame (cut, not scaled; `themes/` predates that) with its empty margins filled (see
`doc/patches/20_themes_132x176.md`, "Feedback popup margins") and colour 21 of SkinScheme.col keeps its S68
value (see `doc/patches/20_themes_132x176.md`: the firmware does not read it).

**Progress bar track, colour 38.** The progress bar widget at A0A33C06 (Dictat.machine recorder and
playback screens, the Media player "Refreshing database" popup, the Java download "Connecting..."
screen, whose widget class A0C7A190 draws it through A0A33C46) draws its empty part in theme
colour 38 (it also reads 34, 39 and 40). The S68 themes have it white or near-white (Siemens Mobile
and Butterflies 255,254,254, Grid 247,255,235, Sunset 241,240,240), so on their white body and popup
the bar was invisible. `make_theme.py` (`progress_track`) sets a colour 38 whose red, green and blue
are all 230 or more to light grey 214,214,214 (alpha kept) and rewrites the CRC of SkinScheme.col
(CRC32 of the text after the `Data` line). DeepBlue keeps its black, which stands out on its blue
body and popups. The built-in "Standard" theme (`2:\Default`, ColorControls.col) is not changed.
Shots: `screenshots/se89_progress_track.png` (Siemens Mobile recorder, refresh popup and Java
"Connecting...", then the same on DeepBlue).

**Disabled menu items, colour 7.** EL71 draws disabled menu items (Contacts > Options > Create
msg...: E-mail, Inst. messaging) in theme colour 7, as S68 and S75 do. In S68's Siemens Mobile it is
pink (232,178,178), so SE89 Siemens Mobile shows them pink, and so does S68 with the same theme
active (`screenshots/se89_disabled_items.png`: SE89, S68 with Siemens Mobile, S68 with its built-in
"Standard" theme, which has grey there). The colour is the theme's and is not changed.

**Calendar week view entry bars, colour 47.** The bar painter (A0B2B560, S68 A04DEA1C) fills the
entry bars with palette index 0x93 = theme colour 47 and the all-day/overflow mark with 0x95 = colour 49,
in EL71 and S68 alike (the palette lookups A0951DB4 and A07F6F60 are the same code). Colour 47 is light
blue 102,204,255 in S68's Siemens Mobile and S75's Siemens theme, so SE89 Siemens Mobile shows light
blue bars. The orange bars in S68 shots come from S68's built-in "Standard" theme (colour 47
255,183,0, colour 49 dark blue); DeepBlue has orange 255,102,0. `make_theme.py` does not touch colour
47; it is the theme's design.

**Settings > Network > Pref. network.** The screen draws the body picture
(`background_picture_body_default`), like the Settings lists: SE89 DeepBlue shows its picture there.
The S68 Siemens Mobile body picture is near-white (248..254), so SE89 Siemens Mobile shows a white body;
S68 shots show a sky because S68 runs its built-in theme (`screenshots/se89_pref_network.png`).

**Openwave colours follow the theme the phone started with.** Openwave (Messages, browser) puts the
theme colours into its skin and documents when it loads them (A07658AA: `$color013`, the dialog text, is
theme colour 29, palette 0x81), and keeps them until the phone is switched off; the dialog frames are the
theme pictures, read when drawn. After switching from Siemens Mobile (colour 29 black) to DeepBlue in
Settings > Themes, Internet > Bookmarks > Delete shows black text on DeepBlue's dark box; after a
restart it is white (`screenshots/se89_openwave_theme_switch.png`). EL71 and S68 have the same code
(S68 A04AB734); all S68 themes have colour 29 black, so it does not show there.

The theme the phone starts with, "Standard" in Settings > Themes, is not one of these files: it is
the set of pictures in `2:\Default`, converted the same way (`doc/files/builtin_theme.md`).

## SE89 DeepBlue: how the 240x320 pictures are converted

`make_theme.py` converts a theme whose "Resolution:" is 240x320 (`from_240x320`) before repacking it.
Every picture gets the size the S75 themes use, the backgrounds the size of the SE89 main area:

| resource | EL71 | SE89 | how |
|---|---|---|---|
| headline, bottom (softkey) bars | 240x32 | 132x22 | 2 px top line -> 1 px, the flat rest stretched; the top 16 rows of the fullscreen headline are the statusbar (below) |
| statusbar | 240x24 | 132x16 | drawn into the top of the fullscreen headline, which the icon bar draws (see below); the statusbar resources are then made from that headline as for 132x176 themes |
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
| wait / PIN animation | 44x145, 58x154 | 24x80, 30x80 | fit into the 32x80 icon box of the wait popup (the PIN screen was not checked); DeepBlue's wait animation is a cyan-framed box with a few rising bubbles, on EL71 as well (`screenshots/se89_deepblue_wait_vs_el71.png`) |
| feedback icons | (EL71 defaults) | 32x85 | EL71 defaults from the flash at 55 %, as for the S68 themes |

**Icon bar.** The firmware draws the icon bar from the top 16 rows of a headline picture
(`doc/patches/20_themes_132x176.md`): in the screens with a header it is the fullscreen headline
(`background_picture_headline_fullscreen`), while the header draws the standard one from its own top.
A theme whose headline pictures are 22 px headlines alone (DeepBlue: a cyan 1 px line, then dark blue)
had that line along the top of the screen as well as at the header top. `make_theme.py` puts the
theme's own `statusbar_fullscreen` (DeepBlue: dark blue, no line), scaled to 132x16, into the top 16
rows of the fullscreen headline, so the icon bar is plain and the cyan line separates it from the
header, as on EL71 (black statusbar, line at the top of the header). The idle screen draws no icon
bar background (wallpaper), as on EL71. Checked with a theme whose headline and statusbar pictures
were coloured by row: icon bar = fullscreen headline rows 0..15, header = standard headline rows 0..21.

Lines are found on the middle row and column of a picture (runs of 1-4 pixels of a colour that
differs from the inside) or as rows of one colour that stand out from the rows next to them, and
are averaged with a box filter so that they stay sharp; the rest is scaled with Lanczos. SkinScheme.col
and the sounds are unchanged: the EL71 colours already fit the pictures (list, calendar, scrollbar
and popup text look as on the EL71).
