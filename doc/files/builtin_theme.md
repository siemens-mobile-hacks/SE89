# Built-in theme ("Standard") at 132x176

Files: `ffs/Config/Default/<picture>` (32 pictures, made by `tools/gen_builtin_theme.py`), and the
19 files of `/Cache/ThemeCache` in `ffs/delete.txt`.

**Where they go:** `2:\Default\` on the phone (drive 2: is the Config drive, FFS_2), over the files
of the same name. Delete the theme cache, `1:\ThemeCache\*.dat` (drive 1: is the Cache drive,
FFS_1), so that the phone makes it again from the new pictures at the next boot. `tools/build.py`
does both for `build/SE89.bin` (`--no-ffs` leaves them out): it runs `gen_builtin_theme.py`, then
`tools/ffs.mjs install`, which deletes the cache files and writes the pictures.

## Where the built-in theme lives

EL71v45 has no theme package in the firmware: its default theme ("LoungeLight", orange and black
with blue and purple popups) is a set of files in `2:\Default`, next to the default melodies and
`PD\` settings. Every theme resource has a key ID; `Registry_GetDefaultResourceNameFromDefine`
(A06B4CC0) maps the ID to a name (2 HeadlineFullscreenBgImage ... 0x12 TabUnselectedBgImage, 0x14/0x15
StatusbarStandard/Fullscreen, 0x65 Wallpaper, 0x67..0x6E the animations, 0x148..0x14C the feedback
icons), and `GetDefaultResource` (A06B5F4C) finds `2:\Default\<name>.*`. A theme that does not set a
resource gets this file; with no theme active every resource comes from here. S68 and S75 do the
same, with 132x176 files.

Settings > Themes lists it as **Standard**, first, above the .sdt themes of `0:\Themes`, and
activating it goes back to the built-in theme (wallpaper included). SE89_initial.bin, like EL71v45,
has no `0:\ActiveTheme`, so the phone starts with it.

**Theme cache.** The firmware does not draw the theme pictures from the PNG files: activating a theme
(Standard too) decodes the 19 background, bar, selection, tab and progress pictures into
`1:\ThemeCache\<resource>.dat` (u16 width, u16 height, u8 type 8, RGB565 pixels) and later boots load
those. If the files are missing, the next boot decodes the active theme's pictures and writes the
cache again. SE89_initial.bin has the cache of the 240x320 pictures, so with only the pictures
replaced the selection bars, popups and tabs stayed 240x320. The build deletes the cache, and the
first boot writes it with the 132x176 pictures (checked: 19 files, 132x116 bodies and popups, after
the first boot of `build/SE89.bin`, and after activating SE89 DeepBlue and Standard again).

None of the 2:\Default pictures is in the picture table (no PIT entry has one of their sizes), so
`tools/gen_pics.py` and this tool do not overlap. The feedback popup symbols (the blue "?" of
"Activate theme?") and the key of "Keypad locked" are PIT pictures, not theme ones.

## Conversion

`gen_builtin_theme.py` reads the pictures from `SE89_initial.bin`, packs them into a .sdt with the
resource names the theme packages use for the same key IDs and "Resolution: 240x320", converts that
with `tools/make_theme.py` (the 240x320 conversion of DeepBlue, see `doc/files/themes.md` for what it
does to each picture), and writes the results back under their 2:\Default names. So the built-in
theme and SE89 DeepBlue are converted the same way, and a change to `make_theme.py` reaches both.

| picture | EL71 | SE89 |
|---|---|---|
| HeadlineStandard/Fullscreen, BottomStandard/Fullscreen | 240x32 | 132x22 |
| StatusbarStandard/Fullscreen | 240x24 | 132x16, the top of the headline (as for every 132x176 theme) |
| BodyStandard, BodyTab, PopupOptions, PopupFeedback | 240x232 | 132x116 (main area) |
| Selection1Line/2Line/3Line, SelectionIconOnly | 232x32/64/96, 32x32 | 120x18/36/54, 18x18 |
| TabSelected/Unselected | 40x32 | 20x20 |
| PopupQuickAccessField, PopupSearchLine | 220x32 | 120x20 |
| ProgressStatusbarImage | 212x26 | 116x15 |
| Wallpaper.jpg | 240x320 | 132x176 |
| Startup, Shutdown, Netsearch animations, Screensaver.gif | 240x320 | 132x176 |
| WaitAnimation.gif, PinInputAnimation.gif | 44x145, 58x154 | 24x80, 30x80 (32x80 icon box) |
| Hint/Negative/Positive/Question/WarningFeedbackIcon | 58x154 | 32x85 (55 %, as in the converted themes) |
| InsertSimAnimation.gif | 58x154 | 30x84 (55 %, the size of the feedback icons; S68 has 26x83) |

Not changed: ColorControls.col (the theme colours, which already fit the pictures, as on the EL71),
the melodies and `test_sweep.aac`. The 32 pictures take 385316 bytes instead of 690153 (304837 bytes
less in FFS_2). Nothing outside the filesystem changes, so no range of `doc/free_space.md` changes
(it has a note).

**Generated, and committed** (about 12 s, the same bytes for the same input): like the .sdt themes,
the pictures are made from `SE89_initial.bin`. They are generated but committed, so the repository has everything the manual install in README.md
needs; the output is the same bytes for the same input, and build.py regenerates them, so a change
shows up in `git status` and is committed with the change that caused it.

## Checked in the emulator

Idle, main menu, Messages list, options popup, "Activate theme?" popup, My stuff tabs, calendar, SMS
editor, keypad lock popup, wait popup (Network info) and PIN2 entry look as on the EL71, scaled:
`screenshots/se89_builtin_theme_compare_1.png` and `_2.png` (EL71, SE89 before, SE89 after, SE89
DeepBlue, S68 with its own built-in theme; the SE89 shots alone in `screenshots/se89_builtin_theme/`
and `se89_builtin_theme_before/`). Switching from Standard to SE89 DeepBlue and back in
Settings > Themes works, and the phone boots with either (`screenshots/se89_builtin_theme_switch.png`:
idle after activating DeepBlue, after a reboot, after activating Standard). The switch-on animation (the
BenQ-Siemens and EL71 logos, as on the EL71) and the "Please insert your SIM card!" screen (emulator
with `--sim none`) show the 132x176 animations.
