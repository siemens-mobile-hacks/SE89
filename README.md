The goal of this project is to get EL71 firmware working on S68. The name for this new hybrid phone is ES89.

Untouched EL71v45 fullflash dump is in EL71v45.bin
The first 3 patches created during previous attempts that make it not crash are in patches. A fullflash dump with these 3 patches applied in ES89_initial.bin.

Now the size of EL71 screen is 240x320 and S68 is 132x176.
We need to create more patches that fully adapt the UI to look well on the smaller screen. EL71 also has an icon bar.

A dump of a clean S68 hardware is in S68v52.bin

You can use Ghidra and pmb887x-emu to help with this work. Ghidra EL71.gzf has another dump loaded - EL71_2022-01-29_22-45-49.bin. Feel free to also create a patched version of that dump that turns it into ES89.

# Plan

Scope: UI only. Hardware differences (keys, camera, etc.) are out of scope for now.
Both screens are portrait: 240x320 (EL71) -> 132x176 (S68).

## Ground rules

- Every patch is a `.vkp` in `patches/`, same style as the existing ones (EL71v45 header,
  cp1251, flash-relative offsets, old/new bytes so it can be verified and undone).
- New patches apply on top of `ES89_initial.bin`, in order, and are numbered (`01_...`, `02_...`).
- Fullflash binaries and the Ghidra export are not committed (see `.gitignore`); builds are
  regenerated from the patches.
- Testing is done in pmb887x-emu only: `--device=siemens-s68` with the built fullflash.
  A patch is accepted only once its screenshots look right and the phone still boots and navigates.

## Phase 0: tooling

1. `tools/` script to apply/verify/revert `.vkp` files and build `build/ES89.bin` from
   `ES89_initial.bin` + the new patches (also usable on the 2022 EL71 dump).
2. Emulator harness: boot a fullflash on `siemens-s68`, send key sequences, save screenshots.
   A fixed set of key scripts walks the screens listed below so every build is compared the same way.
3. Baseline screenshots of `ES89_initial.bin` (cut-off EL71 UI) and of `S68v52.bin` on the same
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
to make an ES89 build from it, checking first that every patch's old bytes match.

# Status

- [ ] Phase 0: tooling and baseline screenshots
- [ ] Phase 1: layout research
- [ ] Phase 2A: layout patches
- [ ] Phase 2B: resource patches
- [ ] Phase 3: 2022 dump build