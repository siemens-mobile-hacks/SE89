The goal of this project is to get EL71 firmware working on S68. The name for this new hybrid phone is SE89.

Untouched EL71v45 fullflash dump is in EL71v45.bin
The first 3 patches created during previous attempts that make it not crash are in patches. A fullflash dump with these 3 patches applied in SE89_initial.bin.

Now the size of EL71 screen is 240x320 and S68 is 132x176.
We need to create more patches that fully adapt the UI to look well on the smaller screen. EL71 also has an icon bar.

A dump of a clean S68 hardware is in S68v52.bin

You can use Ghidra and pmb887x-emu to help with this work. Ghidra EL71.gzf has another dump loaded - EL71_2022-01-29_22-45-49.bin. Feel free to also create a patched version of that dump that turns it into SE89.

# Plan

Scope: UI only. Hardware differences (keys, camera, etc.) are out of scope for now.
Both screens are portrait: 240x320 (EL71) -> 132x176 (S68).

## Ground rules

- Every patch is a `.vkp` in `patches/`, same style as the existing ones (EL71v45 header,
  cp1251, flash-relative offsets, old/new bytes so it can be verified and undone).
- New patches apply on top of `SE89_initial.bin`, in order, and are numbered (`01_...`, `02_...`).
- Nothing in the phone's filesystem (FFS) is patched: a file's place in the flash moves whenever the
  filesystem is written. Such files are delivered as files in `ffs/`, laid out by drive
  (`ffs/Config/...` goes to `2:\...` on the phone), with instructions in `doc/files/`.
  `tools/build.py` copies them into the built flash for the emulator (`tools/ffs.mjs`, node-sie-ffs),
  after deleting the files `ffs/delete.txt` lists.
- Fullflash binaries and the Ghidra export are not committed (see `.gitignore`); builds are
  regenerated from the patches.
- Testing is done in pmb887x-emu only: `--device=siemens-s68` with the built fullflash.
  A patch is accepted only once its screenshots look right and the phone still boots and navigates.

## Phase 0: tooling

1. `tools/` script to apply/verify/revert `.vkp` files and build `build/SE89.bin` from
   `SE89_initial.bin` + the new patches (also usable on the 2022 EL71 dump).
2. Emulator harness: boot a fullflash on `siemens-s68`, send key sequences, save screenshots.
   A fixed set of key scripts walks the screens listed below so every build is compared the same way.
3. Baseline screenshots of `SE89_initial.bin` (cut-off EL71 UI) and of `S68v52.bin` on the same
   screens, as the reference for what "looks well" means.

## Phase 1: find what controls the layout (Ghidra, `/es89/EL71` from EL71.gzf)

- Where `el71v45_fixes_for_s68_hardware.vkp` changed the layer size, and every other place that
  hardcodes 240/320 (or derived values: 239, 319, 120, 160...) or reads the display size from
  the display driver's structures.
- Swilib screen functions (ScreenW/ScreenH, HeaderH, SoftkeyH, YDISP) and the tables behind them.
- The icon bar (status bar) drawing: height, icon positions, which icons it draws.
- Header/softkey bars, menu/list item heights, dialog/popup geometry, idle screen layout.
- Font table and picture table (PIT) locations, formats and sizes, in both EL71v45 and S68v52.
  Both are SGOLD2 firmwares, so the S68 code shows what the 132x176 values and structures should be.
- Analysis done on the 2022 dump in Ghidra maps directly to EL71v45 (same v45 code); any
  address used in a patch is checked against `EL71v45.bin`.

## Phase 2A: layout-only patches (keep EL71 graphics and fonts)

Change sizes, offsets and heights so the EL71 UI fits 132x176, in this order:

1. Global screen dimensions and anything derived from them (full-screen layers, GUIs, clipping).
2. Icon bar: shrink it (smaller height, fewer/rearranged icons), not remove it.
3. Header and softkey bars.
4. Idle screen (clock, operator name, softkey labels, wallpaper scaling/centering).
5. Main menu, then generic lists and option menus.
6. Dialogs, popups, message boxes, input/edit screens.
7. Keyboard lock screen, call screens.
8. Java and browser (the existing patch already resizes their layers).

## Phase 2B: S68 resources (fonts and pictures)

EL71 fonts and icons are sized for 240x320, so after 2A many screens will still be crowded.

1. Compare the EL71v45 and S68v52 font tables (count, order, format) and transplant S68 fonts.
2. Compare the picture tables; replace EL71 pictures with the S68 picture of the same purpose
   where one exists, and scale down the ones that have no S68 counterpart.
3. Find free flash space for the new data; adjust font-height-based layout values from 2A.

2A and 2B are kept as separate patch sets so both results can be compared, and the best
combination is kept.

## Phase 3: 2022 dump

Apply the same patch set (including the 3 initial ones) to `EL71_2022-01-29_22-45-49.bin`
to make an SE89 build from it, checking first that every patch's old bytes match.

# Patch documentation

`doc/patches/` has one file per non-graphic patch: what it changes and why. Update it with the
patch (`tools/doc_layout.py` regenerates the one for `02_layout_code.vkp`). `doc/files/` does the
same for the files in `ffs/` and says where each one goes on the phone.

# Tools

- `tools/build.py [--base se89|el71|el71-2022] [--upto NN] [--only NN,..] [--no-optional]`: copies the base fullflash
  and applies the patches with sieflasher (`/workspace/sieflasher`, `apply --file`, run without
  `--yes` and without a terminal so a patch whose old bytes do not match fails the build instead
  of being force-written). Default output `build/SE89.bin`; `el71` and `el71-2022` apply the 3
  initial patches first (`build/SE89_from_v45.bin` is byte-identical to `SE89_initial.bin`).
  The optional `patches/90_optional_erase_free_space.vkp` (old font and picture data -> FF) is applied
  too unless `--no-optional`; see `doc/patches/90_optional_erase_free_space.md`.
- `tools/emu.py`: headless pmb887x-emu (`build-fresh`) driven through the QEMU monitor; runs on a
  copy in `build/run/<name>/`. `start/stop/key/shot/mon`, and
  `capture <name> <flash> <script> <outdir> [--device D]` to boot, walk a screen script and save PNGs.
  Keys: `f1`/`f2` softkeys, `f3`/`f4` green/red, arrows, `kp_enter` joystick, digits.
- `tools/scripts/el71.txt` (EL71 UI: stock EL71v45 on `siemens-el71`, SE89 builds on `siemens-s68`)
  and `tools/scripts/s68.txt` (S68v52) walk the same 12 screens: idle, main menu, Messages, options
  popup, Create new, SMS editor, save dialog, dialer, Settings, Phone settings, Language, idle.
- `tools/compare.sh <out.png> <dir>...`: one labelled row per screenshot set.
- `tools/make_theme.py <in.sdt> <out.sdt>`: makes a 132x176 (S68/S75) or 240x320 (EL71) theme one
  that SE89 accepts; `tools/gen_themes.py` makes the two themes shipped in `ffs/Data/Themes`
  (SE89 Siemens Mobile and SE89 DeepBlue) and the other converted S68 themes in `build/themes`, not
  installed (`doc/files/themes.md`), and `tools/gen_builtin_theme.py` the built-in "Standard" theme in
  `ffs/Config/Default` (`doc/files/builtin_theme.md`), both run by `build.py`.
- Screenshots live in `screenshots/<set>/` (`screenshots/explore/` is scratch, not committed);
  temporary files go to `tmp/`.

Reference sets: `screenshots/el71v45_reference` (what the UI should contain),
`screenshots/s68v52_reference` (how it should look at 132x176), `screenshots/se89_initial` (start).
`S68v52_en.bin` is `S68v52.bin` switched to English in Phone settings and saved by the emulator
(`--rw`), so the S68 reference has the same strings as the EL71. SE89 locks the keypad after a
while (the slider reads as closed on S68 hardware), so screen scripts run right after boot.

# Status

- [x] Phase 0: tooling and baseline screenshots
- [ ] Phase 1: layout research
- [ ] Phase 2A: layout patches
- [ ] Phase 2B: resource patches
- [ ] Phase 3: 2022 dump build