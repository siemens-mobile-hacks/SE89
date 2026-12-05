# Free flash space

Flash ranges no code or data uses in an SE89 build (all patches applied), for later patches that need
room for data or code. Addresses are flash offsets (A0000000 + offset is the CPU address), ends are
inclusive. Update this file when a patch takes or frees space.

The second and third blocks are FF only with the optional `90_optional_erase_free_space` patch
([doc](patches/90_optional_erase_free_space.md)), which `build.py` applies unless `--no-optional`.
Without it they hold old EL71 font and picture data that nothing uses: still free, but a patch that
puts data there and gives FF as the old bytes needs the optional patch applied first.

| start | end | size | content | how it was verified | used by |
|---|---|---|---|---|---|
| 12FA094 | 15BFFFF | 2908012 (2.77 MB) | FF in `SE89_initial.bin` and in EL71v45 | FF run between the end of firmware data (12FA093) and the language pack (15C0000); load trace (below) saw only the SIM strings | **12FFE00..12FFE5B** menu rows under the search field stub (`02_layout_code`, Thumb code); **12FFE7C..12FFEFF** scrolling text popup inset stub (`02_layout_code`, Thumb code); **12FFF00..12FFF37** media time row stub (`02_layout_code`, ARM code); **12FFF40..12FFF6B** Messages capacity line-gap stub (`02_layout_code`, Thumb code); **12FFF70..12FFFFB** dialer wallpaper stub (`02_layout_code`, ARM code); **1300000..13041FF** switch-on logo, 128x128 8-bit image (1300000..1303FFF) and its 256-colour palette (1304000..13041FF) (`25_boot_logo`, data); **15BFE00..15BFECF** SIM tab strings (`55_sim_tab_strings`) |
| 19AF718 | 1AFFFFF | 1378536 (1.31 MB) | 19AF718..19F6F4F: EL71 font data left unused by `30_fonts_s68`, **erased to FF** by the optional `90_optional_erase_free_space` (fonts section, `tools/gen_fonts.py`), 292920 bytes; 19F6F50..1AFFFFF: FF in EL71v45, the unused end of the language pack before the picture resources at 1B00000 | static: the fonts are reached only through the language pack header (A15C001C/A15C0020), no pointer into the old data; load traces (below) | none |
| 1CB8A5B | 1FFFFFF | 3437989 (3.28 MB) | 1CB8A5B..1FEBA45: EL71 picture data left unused by `40_pictures`, **erased to FF** by the optional `90_optional_erase_free_space` (pictures section, `tools/gen_pics.py`), 3354603 bytes; 1FEBA46..1FFFFFF: FF in EL71v45 | static: every PIT entry points at new data, no word outside the PIT equals an EL71 picture address; load traces (below) | none |

Free ranges in use, so subtract them before using the first range: 12FA094..12FFDFF (23916 bytes), 12FFE5C..12FFE7B (32 bytes),
12FFF38..12FFF3F (8 bytes), 12FFF6C..12FFF6F (4 bytes), 12FFFFC..12FFFFF (4 bytes), 1304200..15BFDFF (2866176 bytes), 15BFED0..15BFFFF (304 bytes).

## Moving boundaries

- **19AF718** is where the converted fonts end. `tools/gen_fonts.py` packs them from 19348C4 over
  the EL71 fonts and leaves the rest of the old font data unused (the optional patch erases it), so the start of the free block moves
  with the fonts. It prints the boundary; [30_fonts_s68](patches/30_fonts_s68.md).
- **1CB8A5B** is where the new pictures end. `tools/gen_pics.py` packs them from 1B07068 over the
  EL71 pictures and leaves the rest of the area up to 1FEBA45 unused (the optional patch erases it), so a picture change moves the start
  of the free block (bigger pictures take from it). It prints the boundary and fails if the data
  does not fit; [40_pictures](patches/40_pictures.md).

A patch that puts data in these two blocks should take space from their end (1AFFFFF, 1FFFFFF)
downwards, so the generators keep room to grow, and the generators' erase must stop below it.

## Not counted as free

- The pictures of the built-in theme are files in the filesystem (`2:\Default`, FFS_2), not data at a
  fixed address: their 132x176 versions are smaller (304837 bytes less), which frees filesystem
  space only ([builtin_theme](files/builtin_theme.md)).

- 2000000..203FFFF is FF too, but 2000000 is the end of the firmware in the region list at
  A008FD24 (A14C0000, A15C0000, A2000000); what follows (data at 2040000) is not firmware.
- 195A3D4..195A3DB: 8 bytes of padding before the EL71 font table, between the new fonts.
- 1400000 and 14C0000 inside the first range appear as values in firmware tables (A00747B8,
  region list A008FD2C), with no code found that uses them; no load was traced there. Prefer the
  rest of the range, or check again before using 14C0000..15BFFFF.

## How it was checked

- **FF and patches:** the ranges, minus the users, are FF in `build/SE89.bin`; the only patch
  records in `patches/*.vkp` with FF as old data are those of the two users above.
- **Load traces:** memwatch (`loads=on`, which logs every CPU read in a range) ran over each range
  while booting and browsing: main menu, Messages, the SMS and e-mail editors with Cyrillic T9 text,
  the symbol table, Settings, Phone settings, the language list, Organiser, calendar, browser
  bookmarks, a Java game, the main menu tour (`tools/scripts/se89_tour.txt`: calls, contacts, call
  records, Internet, camera, Organiser, Games, media player database refresh, alarm, Extras, My stuff,
  Inbox, Draft), calculator, unit converter, notes, the Contacts tabs including SIM, My stuff sounds
  and the media player playing. Result: no load in 19348C4..195A3DB and 195A4FC..1AFFFFF on the
  build with the fonts at 1300000 (the old font data was already unused); no load in 19AF718..1AFFFFF
  or 1CC459F..1FFFFFF (the tail start at the time) on the build with the erase; in 12FA094..15BFFFF only the SIM strings at
  15BFE00..15BFE9D (the stubs at 12FFF00, 12FFF40 and 12FFF70 are code: instruction fetches are not loads). Control ranges
  (the font table, the new fonts) logged loads as expected.
