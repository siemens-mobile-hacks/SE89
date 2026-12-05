# Icon sets

`icons/<set>/NNNN.png` replaces EL71v45 picture `NNNN` (index in the EL71 picture table, PIT) in
`patches/40_pictures.vkp`. `tools/gen_pics.py --icons A,B,...` takes each picture from the first
set that has it, and scales the EL71 picture for the rest. The default is `s75v40,el71-scaled`.

| set | what | made by |
|---|---|---|
| `s75v40` | S75v40 pictures (`/workspace/fullflashes/S75v40lg1.bin`) for 993 of the 1701 EL71 pictures; `sources.csv` lists the S75 picture of each and how it was paired | `tools/icons.py s75v40` |
| `el71-scaled` | every EL71 picture scaled by 132/240 (16 px status icons by 16/24): the pictures of the builds before the S75 set | `tools/icons.py el71-scaled` |

Any RGBA PNG can be dropped into a set, or a new set made and put first in `--icons`, e.g.
`--icons custom,s75v40,el71-scaled`. A picture should not be larger than the EL71 original (the
data is written over the EL71 picture data, and the screens are laid out for that size).
`tools/icons.py sheet SET --rows A:B` draws a set's pictures next to the scaled EL71 ones.

After changing a set: `tools/gen_pics.py` and `tools/gen_flexmenu.py` (writes
`ffs/Config/japp/FlexMenu/flexmenu.properties`; the main menu selection is
centred using the sizes of pictures 873 and 886), then `tools/build.py`.

The icon bar battery (458..479) and network pictures (524..595) are not paired by look but by
the state the S68 code shows them for (`ICONBAR_*` in `tools/icons.py`). EL71 draws the GPRS/EDGE
label inside its network picture; S68/S75 show GPRS as a separate 14x14 icon, so those pictures
are the S75 signal picture with the GPRS icon right of it (45x14). S68/S75 have no EDGE icon: it
is drawn with the glyphs of the GPRS icon. Their positions are in `02_layout_code` (Battery icon,
Network icon, Icon bar middle icons).

The main menu pictures (873..950: unselected icons, selected animation frames, header icons) are
paired by name from the firmwares' picture name tables; EL71 has 5 frames per selected icon, S75
up to 12, so the EL71 frames get S75 frames spread over the whole animation.
