# SE89: EL71 firmware on a Siemens S68

SE89 is the BenQ-Siemens EL71 firmware (v45) running on S68 hardware. The EL71 user interface is
made for a 240x320 screen; SE89's patches and files adapt it to the S68's 132x176 screen: layout,
S68 fonts and pictures, the S68 key assignments and main menu, and themes that fit the small screen.

This guide turns an EL71v45 fullflash into an SE89 fullflash by hand, without the build scripts.

Each row: the EL71 firmware on S68 hardware before the patches, SE89, and the S68's own firmware.

![EL71 unpatched, SE89 and S68: idle, main menu, dialer, Messages, SMS editor, Options menu, symbol table, save-draft query](doc/images/compare.png)

## What you need

- An EL71v45 fullflash, `EL71v45.bin` (64 MiB). Keep the original and work on a copy.
- The files of this repository: `patches/` (the .vkp patches) and `ffs/` (the files that go into
  the phone's file system). Download it (on GitHub: **Code** > **Download ZIP**) and unpack it.
  *Optional:* the SE89 package, `SE89.zip` (made with `tools/build.py --release`), has the same
  files plus this guide and the docs, if you got that instead.
- [Siemens web tools](https://tools.siepatch.dev) in a Chromium-based browser (Chrome, Edge). Steps
  2 and 3 run on the file in the browser; no phone is needed for them.
- For step 4, a flasher for your S68, or an emulator.

## Steps

1. **Copy** `EL71v45.bin`, for example to `SE89.bin`.

2. **Apply the patches.** In [web tools **Flasher/Patcher**](https://tools.siepatch.dev/flasher), tab **Fullflash file (.bin)**, and
   click **Open .bin file** to open the copy. Then apply each patch in `patches/` in this order:
   click **Open .vkp**, choose the patch, click **Apply**, answer OK to "Apply the patch?", and wait
   for "Applied successfully".
   1. `el71v45_fixes_for_s68_hardware.vkp`
   2. `el71v45_no_gpio_hwid_read.vkp`
   3. `el71v45_set_L2F50333T_instead_JBT6K71_by_default.vkp`
   4. every numbered patch but 90, in the order of their numbers (today `01_layout_rects.vkp`,
      `02_layout_code.vkp`, `20_themes_132x176.vkp`, `25_boot_logo.vkp`, `30_fonts_s68.vkp`,
      `40_pictures.vkp`, `45_openwave.vkp`, `50_java_list_date.vkp`, `55_sim_tab_strings.vkp`,
      `60_model_s68.vkp`)
   5. *Optional:* `90_optional_erase_free_space.vkp`. It only erases old font and picture data that
      SE89 no longer uses; the phone works the same without it. It is large and takes a while.

   Click **Save** (the one next to **Open .bin file**) and keep the downloaded file
   (`SE89_<date>_From_00.bin`): that is the patched fullflash.

3. **Change the files in the phone's file system.** In web tools open **File Explorer**, choose
   **Fullflash**, click **Open fullflash** and open the patched file. The folders `Data`, `Cache`
   and `Config` are the phone's drives 0:, 1: and 2:; `ffs/Data` and `ffs/Config` in the repository
   mirror `Data` and `Config`.
   1. Delete the files `ffs/delete.txt` lists:
      - in `Data` > `Themes`, delete `DeepBlue.sdt` (the **Delete** button in its row; it is the
        240x320 EL71 theme);
      - in `Cache` > `ThemeCache`, tick the box in the table header to select all files, then
        **Delete selected** (the phone makes this cache again at the first start).
   2. Copy the repository's files in:
      - in `Data` > `Themes`, **Upload files**: the two .sdt files from `ffs/Data/Themes`;
      - in `Config`, **Upload folder**: `ffs/Config/Default`, and confirm overwriting the files;
      - in `Config`, **Upload folder**: `ffs/Config/japp`, and confirm overwriting.
   3. Click **Save** (next to the file name at the top) and keep the downloaded file: that is the
      SE89 fullflash.

4. **Flash it**, or try it in an emulator first.
   - Phone: write the SE89 fullflash to the S68 with [web tools **Flasher/Patcher**](https://tools.siepatch.dev/flasher) (tab **Phone**,
     **Write Memory**) or with V_Klay.
   - Emulator: open the file in the web emulator (pmb887x-emu-web) or run
     `pmb887x-emu --fullflash SE89.bin`. The patch `60_model_s68` marks the flash as an S68, so both
     pick the S68 board by themselves; no device has to be chosen.

5. **Start the phone.** The first start takes a little longer. The built-in "Standard" theme is
   active: the EL71 look, shrunk to 132x176.

6. *Optional:* **choose an SE89 theme.** Settings > Themes lists "Standard" and the two SE89 themes
   (SE89 Siemens Mobile, SE89 DeepBlue). Select one, press **Preview** (left softkey), then
   **Activate**, and wait until "Please wait..." is gone.

7. **Before you start a preinstalled Java app for the first time, set the date to 2007.** The games
   and applications in My stuff (Brick Challenge, NY Nights, Blog2Go, Download Assistant,
   Mobipocket Reader, PhotoEditor) are signed with a certificate that expired in 2014; at today's
   date the phone says "Installation failed. Certificate expired!". Set Settings > Clock >
   Time/date to any day in 2007, start each app once, then set the date back. Apps installed this
   way keep working. In the web emulator, Advanced > Date and time > "Year 2007" starts the phone in
   2007. Details: [doc/files/java_apps.md](doc/files/java_apps.md).

## What it looks like

More screens next to the unpatched EL71 firmware and the S68's own firmware:

![EL71 unpatched, SE89 and S68: Contacts new entry, calendar month and day, Alarm clock, My stuff, Media player, Settings, Themes](doc/images/compare2.png)

SE89 on its built-in Standard theme, then on the SE89 Siemens Mobile and SE89 DeepBlue themes:

![SE89 screens on the Standard theme, then on SE89 Siemens Mobile and SE89 DeepBlue](doc/images/tour.png)

## Other tools

- Patches (step 2) can also be applied to the file with V_Klay ("Work with: File with part of
  Flash", then Apply Patch; it changes the file itself) or with the sieflasher command line
  (`sieflasher apply --file SE89.bin patch.vkp`).
- No other tool we know of writes files into a fullflash image. Without web tools' File Explorer,
  flash the patched file from step 2 and copy the files to the phone afterwards over a cable, as
  `ffs/` lays them out: `ffs/Data/x` to `0:\x`, `ffs/Config/x` to `2:\x`, and delete
  `0:\Themes\DeepBlue.sdt` and `1:\ThemeCache\*.dat`. Drives 1: and 2: may be hidden on a phone
  over the cable, so the file-explorer way in step 3 is the safer one.

What each patch and file does: [doc/patches](doc/patches/README.md) and [doc/files](doc/files/).

## Building from source / development

[doc/development.md](doc/development.md)
