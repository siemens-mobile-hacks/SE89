# Icon sets

`icons/<set>/NNNN.png` replaces EL71v45 picture `NNNN` (index in the EL71 picture table, PIT) in
`patches/40_pictures.vkp`. `tools/gen_pics.py --icons A,B,...` takes each picture from the first
set that has it, and scales the EL71 picture for the rest. The default is `s75v40,drawn,el71-scaled`.

| set | what | made by |
|---|---|---|
| `s75v40` | S75v40 pictures (`/workspace/fullflashes/S75v40lg1.bin`) for 1328 of the 1701 EL71 pictures; `sources.csv` lists the S75 picture of each and how it was paired | `tools/icons.py s75v40` |
| `drawn` | pictures S68/S75 have none for, drawn in the S75 style from S75 parts: icon bar status icons 485 (phone with vibration waves), 516 (data import), 517 (divert to voice mail), the 303 header (two heads and a list) and 345 (Online status green dot); and S75 pictures narrowed to the 16 px EL71 slot: 598 (S75 589 without its empty columns), 378/379 (copy arrows, S75 417/418) and 1646 (S75 1701); and the S68 book for the Contacts header 302 (S68 342; S75 342 is a phone) | `tools/icons.py drawn` |
| `el71-scaled` | every EL71 picture scaled by 132/240 (16 px status icons by 16/24): the pictures of the builds before the S75 set | `tools/icons.py el71-scaled` |

Any RGBA PNG can be dropped into a set, or a new set made and put first in `--icons`, e.g.
`--icons custom,s75v40,el71-scaled`. A picture should not be larger than the EL71 original (the
data is written over the EL71 picture data, and the screens are laid out for that size).
`tools/icons.py sheet SET --rows A:B` draws a set's pictures next to the scaled EL71 ones.

After changing a set: `tools/gen_pics.py` and `tools/gen_flexmenu.py` (writes
`ffs/Config/japp/FlexMenu/flexmenu.properties`; the main menu selection is
centred using the sizes of pictures 873 and 886), then `tools/build.py`.

The icon bar battery (458..479) and network pictures (524..595) are not paired by look but by
the state the S68 code shows them for (`ICONBAR_*` in `tools/icons.py`). EL71 writes a one-line
GPRS/EDGE label over the lower right of its network picture; S68/S75 have no such pictures, so
those are the S75 29x14 signal picture with the label drawn over it in the EL71 style (light box,
EL71 glyphs redrawn at 3x5). Their positions are in `02_layout_code` (Battery icon, Network icon,
Icon bar middle icons).

The main menu pictures (873..950: unselected icons, selected animation frames, header icons) are
paired by name from the firmwares' picture name tables; EL71 has 5 frames per selected icon, S75
up to 12, so the EL71 frames get S75 frames spread over the whole animation.
