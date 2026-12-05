#!/usr/bin/env python3
"""Write doc/patches/02_layout_code.md: every record of patches/02_layout_code.vkp by purpose.

  doc_layout.py

The sections below say what each group patches and why; the address tables come from the site
lists in tools/gen_layout.py, so the document follows the patch. A site that no section covers
stops the script: add it to a section (or a new one) when adding sites to gen_layout.py. A site
in more than one section stops it too.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_layout as g  # noqa: E402

ROOT = g.ROOT
OUT = os.path.join(ROOT, 'doc', 'patches', '02_layout_code.md')

# (title, why, [(lo, hi) EL71 address ranges, inclusive])
SECTIONS = [
    ('Screen size and the main LCD layer',
     'EL71 code builds its screen size from immediates (240 = 0xF0, 320 = 0xFF + 0x41). The main LCD '
     'layer is the screen buffer every screen draws into; at 240x320 it is larger than the S68 display '
     'and drawing goes off the visible area. Each value is the one the S68v52 firmware has at the '
     'matching code (address in brackets).',
     [(0xA08DC09A, 0xA08DC0A4), (0xA05AB6F6, 0xA05AB6FC), (0xA0A2D172, 0xA0A2D174),
      (0xA071053A, 0xA071053C), (0xA0A2D066, 0xA0A2D066), (0xA0A2D14C, 0xA0A2D14C)]),
    ('Icon bar and header',
     'EL71 has a 24 px icon bar and a 32 px header. SE89 keeps the icon bar, shrunk to 16 px, '
     'and uses the S68 22 px header below it, so the main area starts at y 38. '
     'S68 has no icon bar above its header, so where S68 has 0 the SE89 value is the icon bar height.',
     [(0xA09622D0, 0xA09622D6), (0xA0A31888, 0xA0A31CC8), (0xA0A27360, 0xA0A2AA4E), (0xA05C25A6, 0xA05C25B0),
      (0xA07C08FC, 0xA07C08FC)]),
    ('GUI region table',
     'A095E8xx fills the table of screen regions (icon bar, header, main area, softkey bar) that the GUI '
     'uses to place windows. Without it, screens open with EL71 positions.',
     [(0xA095E8BE, 0xA095E8DA)]),
    ('Default RECTs and softkey bar',
     'A RECT of all zeros means "whole screen" and is replaced by a hardcoded EL71 screen size. The '
     'softkey bar top is 154 (176 - 22) as on S68.',
     [(0xA0A2BDF4, 0xA0A2BE18), (0xA06702B6, 0xA06702B8)]),
    ('Theme background behind a rect',
     'A0670242 redraws the theme background behind a rect (used by the icon bar). It picks the picture by '
     'the rect top: icon bar, headline, body or softkey bar, with the EL71 bands 0..23, 24..55, 57..287 '
     'and 288..319, and draws the picture from the band top. On SE89 the header (16..37) fell partly in '
     'the icon bar band and the softkey bar (154) in the body band. The bands are the SE89 ones: 0..15, '
     '16..37, 38..153 and 154..175; the body and softkey picture tops were already mapped.',
     [(0xA067025C, 0xA067028E), (0xA0670322, 0xA0670322)]),
    ('Battery icon',
     'The battery is drawn at a fixed position at the right of the icon bar (EL71 52x16 at 182,4). '
     'SE89 uses the S68/S75 battery pictures (29x14, tools/icons.py), so it is placed as on S68: '
     'at 101,2, with the rect 101..128 x 2..15 cleared and checked for redraw.',
     [(0xA05C231C, 0xA05C235C), (0xA05C2BB0, 0xA05C2BF8)]),
    ('Network icon',
     'The signal strength picture is drawn at the left of the icon bar (EL71 52x16 at 6,4, with a GPRS '
     'or EDGE label in the picture). SE89 uses the S68/S75 signal pictures (29x14); with GPRS or EDGE '
     'the label is written over their lower right as in EL71 (tools/icons.py). It is placed as on S68: '
     'at 3,2, with the rect 3..33 x 2..15 cleared and checked for redraw.',
     [(0xA05C25E4, 0xA05C261A)]),
    ('Icon bar middle icons',
     'Status icons that appear while something is going on (the envelope while an SMS is sent, alarm, '
     'silent mode, keypad lock, call divert, ...) are spread over a region between the network icon and '
     'the battery (A05C2A40): EL71 shows at most 6 icons of 16 px over x 58, 124 px wide, with the gap '
     '(124 - 16n) / (n + 1) (special cases: 2 icons at x 88 with gap 30, 5 icons at x 72 with gap 4), '
     'cleared with a rect 62..180, at y 4. S68 (A0267BB8) shows at most 4 icons of 14 px over x 33, 68 px '
     'wide, with the gap (68 - 14n) / (n + 1), cleared 35..99, at y 2. With only the region moved, SE89 '
     'still spread 16 px per icon for the 14 px S75 pictures and 4 or more icons overlapped. The cap, '
     'the region, the gap formula (rewritten in place: muls by 14 instead of the shift by 4), the icon '
     'width in the redraw rect and the pitch are the S68 ones; the 2-icon case gets the S68 formula\'s '
     'values (gap 13, x 46) and the 5-icon case can no longer happen. y 2..15 as the other icon bar pictures.',
     [(0xA05C2A14, 0xA05C2B24)]),
    ('Idle screen',
     'Idle screen text rows (date, clock, operator name, info lines) and the info picture are placed '
     'with hardcoded widths and y values; mapped to the S68 idle rows, moved down by the icon bar.',
     [(0xA0670C7A, 0xA0670EE8), (0xA06714A4, 0xA06714A8), (0xA0670338, 0xA0670338), (0xA05C6102, 0xA05C6102)]),
    ('Text editor (SMS and other input)',
     'The editor keeps its own text surface (stride 2 * width bytes), input field and line positions. '
     'With the EL71 stride the text came out skewed; the field and line positions are the S68 ones.',
     [(0xA06D7C4E, 0xA06D7C4E), (0xA06D7CF2, 0xA06D7CF2), (0xA06D9AB6, 0xA06D9ADC)]),
    ('Input mode indicator of date and time fields',
     'The header shows the input mode of the focused field (A0A23F56; S68 A08893C8, the same code). Its '
     'picture comes from a table of 54 entries (A0C5E320, getter A0A30958; S68 A0A2A640) that EL71 and S68 '
     'fill alike: 48 calendar, 49 clock, 50 and 51 "Fn" and "Fn" lock (S68: the cursor picture). S68 shows '
     'entry 48 for a date field and 49 for a time field; EL71 shows 50 and 51, so Calendar settings > Start '
     'of day and New entry > Start date showed a lock and "Fn" instead of the clock and the calendar. Not a '
     'picture pairing: EL71 1331 (calendar) and 1333 (clock) are the S75 pictures already. The indices are '
     'the S68 ones.',
     [(0xA0A24240, 0xA0A2424A)]),
    ('Tab bar',
     'Tabs (Contacts, My stuff) are a widget with a hardcoded 204x32 rect at y 56; S68 size 104x20 at '
     'x 14, at the top of the main area.',
     [(0xA0A2EEE6, 0xA0A2EF02)]),
    ('Tab bar overflow ("more" tiles)',
     'When a tab bar has more tabs than fit, the EL71 layout (A0B037D2) puts a "more" tile (tab items '
     '-2 and -1: the theme tile without an icon) at the side where tabs are scrolled away, in the slot '
     'of a tab. My stuff has six tabs (My stuff, MultiMediaCard, 0:\\, 1:\\, 2:\\, 4:\\) and the 104 px '
     'bar fits five 20 px tiles, so it showed four tabs and an empty fifth tile (EL71 does the same at '
     '240x320). S68 and S75 have no such tile. The "more" tiles are never shown now: the bar shows five '
     'tabs and scrolls by whole tabs to keep the selected one visible. Tab bars that fit (Contacts) do '
     'not change.',
     [(0xA0B0389E, 0xA0B0399A)]),
    ('Memory assistant tabs (romized Java com/siemens/mp/app/memoryassistant)',
     'Settings > Phone settings > Memory assist. is a romized Java screen that draws its own two tabs '
     '(phone, memory card) instead of using the tab bar widget. The constructor (A02C3004) sets the cell '
     'height and width to 25 and the paint method (A03758B4) adds EL71 constants to them: cells 35x25 '
     'filled from 3 px above the bar, icons at + 5, - 1, tab lines at x + 35 and x + 45, the line under the '
     'tabs at y 25, the list from 10 px below that (f1c + 10). On SE89 the bar had 35x26 cells, a 7 px gap '
     'and the list from y 71 (4.5 rows). S75 has the same classes (constructor A073682F, paint A07D0264) '
     'with 20 for both sizes, icons at + 3, + 3, the line under the tabs at y 19 and the list from f1b, '
     '24 px under the screen top. The constants are rewritten in place (S68 has no memory card tab): 20x20 '
     'cells at x 14 and 34, lines at x 14, 34, 54, the line under the tabs at y 19 and the list 24 px under '
     'the top, as on S75; the list now shows 5 rows.',
     [(0xA02C3006, 0xA02C300C), (0xA037590F, 0xA0375B7E)]),
    ('Feedback dialog icon box',
     'Information, warning and question popups reserve a 58x154 box for the theme icon. The SE89 theme '
     'icons are 55% of the EL71 ones (tools/make_theme.py), 32x85, and the built-in ones (PIT 1316, 1317, 1324..1327) '
     '26x87 or 32x85. The dialog content is at least as high as the box and the icon, and the popup has a '
     '58 px content area (popup RECT 58..133 less an 18 px top row), so with 85 the content scrolled '
     '(Stopwatch "Save changes?"; S68: box 24x80 in a 16 px taller popup). The box is 32x52 and '
     'tools/gen_pics.py cuts the built-in icons to the 52 rows around the picture. The text next to it '
     'starts at x 78 with width 148 (A09606C6), which ran off the right edge ("Profile ac" cut); S68 '
     'puts it at x 40, width 82. Popups without the icon box use x 14, width 212 and a 14 px margin; S68 8, 116 and 10.',
     [(0xA0A2FA06, 0xA0A2FA0A), (0xA09606C6, 0xA09606C8), (0xA09607CC, 0xA09609A6)]),
    ('Openwave UI (messaging, browser)',
     'Openwave (Messages, browser) has its own font sizes and dialog layout in 16.16 fixed point. The '
     'font sizes are the S68 ones; the dialog padding, margins and icon box are the S68 values, so the '
     'text is not pushed to x 71 by a 58 px icon box. The font table ascents/descents are raised so '
     'ascent + descent is the height of the S68 font, otherwise the top row of glyphs was cut. S68 does '
     'not set the dialog text width (no call to A01992F4); EL71 sets the screen width - 24 and SE89 the '
     'screen width - 10 for dialogs with an icon: with - 8 the text ran to x 129 and Internet > Bookmarks > '
     'Delete wrapped "Are you sure you / wish to delete?" in 2 lines, S68 and S75 in 3 ("Are you sure / '
     'you wish to / delete?", lines up to x 122); - 9 already wraps it like S68. With - 12 the SMS editor '
     'query "Save unfinished message to drafts?" took 4 lines, because "Save unfinished" (x 31..125 on '
     'S68) did not fit; S68 shows it in 3. - 9 .. - 11 give the S68 breaks of both, - 10 is the middle; '
     '"Delete all" wraps the same with - 8 .. - 13.',
     [(0xA0764E04, 0xA0764E72), (0xA0191848, 0xA01918A2), (0xA087F258, 0xA087F258 + 20 * 12)]),
    ('Openwave symbol picker (SMS editor)',
     'The symbols that * opens in the Openwave editors (SMS, MMS) are a grid picker (A00B3726, S68 '
     'A00B1ADA; the symbols are the UTF-8 string at A019D128) laid out in 16.16 fixed point: cells of '
     '26x30 (A00B3D72), 5 rows high, 8 cells wide at x 16 and the top 2 rows + 16 above the middle of '
     'the content layer. On SE89 the 240 px EL71 grid showed 4 columns of 26 px, rows 30 px apart and '
     'the cursor ran off the screen. The cells and the height are the S68 ones (15x18, 4 rows + 6, '
     'top 2 rows + 4 above the middle); the width stays 8 cells + 6 = 126 px, centred at x 3 (S68 does '
     'not move or size the grid horizontally). As on S68/S75 the grid is 8x4 and scrolls row by row to '
     'the last symbol.',
     [(0xA00B3D76, 0xA00B3D7C), (0xA00B3786, 0xA00B3786), (0xA00B379A, 0xA00B379C), (0xA00B37AC, 0xA00B37AC)]),
    ('Openwave emoticon picker (SMS/MMS editor)',
     'Options > Emoticons in the Openwave editors opens a second grid picker (layout A076A3F4, cell size '
     'A076A7B4; S68 A04AFD6C/A04B00F6) built like the symbol picker: cells of 26x30, 5 rows high, 8 cells '
     'wide at x 16 and the top 2 rows + 16 above the middle of the content layer; the icons are drawn at '
     'the offset given by the emoticon set + (1, 5). On SE89 its first row was above the content area '
     'and the 214 px grid was cut at the right edge. S68 takes the cell size and the icon offset from the '
     'emoticon set (A076A64C reads them into the picker, 24x20 on screen) without adding anything, puts '
     'the top 2 rows above the middle, makes it 4 rows + 6 high and keeps the layer x and width, which '
     'gives 5 columns starting at x 4. The same is done here (the second position and size calls of the '
     'layout now set the values the layer already has).',
     [(0xA076A7B8, 0xA076A7C0), (0xA076A688, 0xA076A68E), (0xA076A452, 0xA076A452), (0xA076A468, 0xA076A49A)]),
    ('Openwave content area below the header',
     'The Openwave host keeps the display geometry it gives Openwave (context 0xd, set at A06D7C1E, '
     'A06D7CB0 and A06D7D16): the content starts at y0 = the 24 px EL71 icon bar, or with a title at '
     'title height + 23, and the page height subtracts the 24 px again (A06D460A). The host also draws '
     'the theme header picture for Openwave screens at y 24 (A06D8F00). With the 22 px header the '
     'content (lists, editors, tabs, popups) started at y 45 and a second header picture left its '
     'bottom line at y 43..44: an empty 8 px band and a double line under the header in the SMS/MMS '
     'editors, message lists and settings, templates and the browser. S68 has 0 and title height - 1 '
     'there (no icon bar); SE89 adds its 16 px icon bar instead of 24, so the content starts at y 37/38 '
     'right below the header.',
     [(0xA06D8F00, 0xA06D8F00), (0xA06D7C3E, 0xA06D7C48), (0xA06D7CCA, 0xA06D7CCE), (0xA06D7D28, 0xA06D7D28),
      (0xA06D4628, 0xA06D4628)]),
    ('Openwave header scroll arrow',
     'When an Openwave screen can scroll (forms such as browser Setup), the host (A06D8BC2, S68 A0471F6E) '
     'draws an up/down arrow picture (89..92) at the right end of the header and pads the right-hand '
     'header text with spaces to make room for it. EL71 reserves the arrow width - 12 and draws the '
     'arrow at x 239 - width, y 26; if the room plus the text is over 37 px there is no arrow. With the '
     '11 px S75 arrow the room was 11 - 12 = 255 (8 bit), so SE89 never showed the arrow. Room, limit, x '
     'and y are the S68 ones (y + the 16 px icon bar), as on S68 the arrow is at x 118..128 in the header.',
     [(0xA06D8D8C, 0xA06D8D8C), (0xA06D8DA2, 0xA06D8DA2), (0xA06D8F3C, 0xA06D8F40)]),
    ('Openwave browser Setup forms',
     'Browser Options > Setup... > Browser and Protocol parameters are Openwave XML forms '
     '(gen_openwave.py) whose x and widths come from variables that A076B6D6 (S68 A04B101A) sets: '
     '$(icborderhorizontal) 8.0, $(icwidth) W - 16 and $(ic_cb_width) W - 56. With the EL71 values every '
     'label, radio button and checkbox started 6 px right of S68 and "Configurable URL" wrapped to a '
     'second line. S68 has 2.0, W - 4 and W - 29; the timeout field position for right-to-left '
     'languages uses the same width.',
     [(0xA076B72C, 0xA076B7F8), (0xA076C4C6, 0xA076C4CE)]),
    ('Other screens with a 240 px width or the EL71 main area',
     'RECTs and widths found by comparing with the matching S68 code (main area bottom 153, x2 131, '
     'right edge line, centring width).',
     [(0xA0639AE0, 0xA0639AE0), (0xA0790A5C, 0xA0790A68), (0xA0A863CC, 0xA0A863D4)]),
    ('Line gaps in the editor (contact entry form)',
     'Text lines get a gap below them from two places. The editor (A0AFB6B4) writes a line-gap control '
     'code (0xE029 + value, read by A09550BE) after each item: EL71 6, or 10 for item type 1; S68 has the '
     'same code with 1 and 4 (A092BE42). The text widget (A0A35A86) also sets a gap by font: 2 px for '
     'fonts 0/1, 6 px for fonts 4/5; S68 has the same widget without this step (A089ADD2 goes straight '
     'to the layout). In Contacts > New entry the rows were 43 px apart (label line 18, field line 25); '
     'with the S68 values they are 31..32 px apart, S68 32. The code applies to the line it is on. S68 '
     'writes it before the newline that ends the item (label, code, value, newline: A092BE2C..A092BE76), '
     'EL71 after it, at the start of the next line, so the label got no gap and the field the label\'s. '
     'In one-field editors (Settings > Call settings > Divert > Set, "Divert to:") the field was 15 px '
     'below the label, S68 19. The code and value now go at the index of that newline + 0 and + 1 instead '
     'of + 1 and + 2, so before it, which gives the S68 text in memory and the S68 rows + 16: Divert field at '
     '57 (S68 41), contact form labels 60, 92, 124 and the first field 76 (S68 44, 76, 108 and 60).',
     [(0xA0A35AAA, 0xA0A35AAE), (0xA0AFB6B6, 0xA0AFB6DE)]),
    ('Contact detail view',
     'Contacts > (entry) shows the name, numbers and other fields as rows of a view (A0773592, layout '
     'A0773D32, row rects A07737xx, row measuring A07D00xx/A07D01xx/A0774010) with EL71 values in code: '
     'area (0,78,239,287), first row at y 95 (EL71 main area 56 + 32 px tab bar + 7), no rows from y 301, '
     'rows x 8..231 with the text at x 35 after a row icon, and 208 px of visible rows for scrolling. On '
     'SE89 the name was 37 px below the tab bar. The values are the S68 ones moved down by the icon bar: '
     'S68 shows the name at y 47 (6 px under its tab bar) and the numbers at x 23 after a 14 px icon; '
     'the visible height is 63..153. The S68 code differs, so there is no matching address. The '
     'scrollbar is a child of the view whose RECT comes from the child template (A0886FB4, int16 '
     '236,95,239,301): it was drawn at x 236..239, off the screen. S68 draws it at the right edge, the '
     'track at x 130 and the thumb 129..131 from the first row down to the softkey bar, as SE89 lists do.',
     [(0xA077360E, 0xA0773954), (0xA0773DE2, 0xA0773E40), (0xA07D00B4, 0xA07D05DC), (0xA0774026, 0xA077404A),
      (0xA0886FBC, 0xA0886FBC)]),
    ('Surface getpixel',
     'el71v45_fixes_for_s68_hardware.vkp turned the surface getpixel (A0A19204) into "bx lr" because '
     'reading the 240x320 screen crashed. It then returned the surface address as the pixel colour, so '
     'scrolling text in lists and headers got an olive (0x9D00 from A8EA9D00) or purple background. '
     'With the 132x176 screen the original instruction works and is restored.',
     [(0xA0A19204, 0xA0A19204)]),
    ('List icons (FlexMenu Java)',
     'The romized FlexMenu Java code creates 26x26 list icon images. Lists make the icon column '
     'min(width / 3, icon width), so 26 px icons narrowed the text until it scrolled. S68 uses 14x14.',
     [(0xA03039FC, 0xA03039FC)]),
    ('Picture viewer (My stuff > Pictures)',
     'The viewer used the EL71 screen size 240x320 (A073C574). On "down" it decoded the next picture at '
     'that size into a buffer allocated for the 132x176 screen; the copy (A06A0408) took a data abort '
     'at the end of the buffer and the viewer task stopped, which looked like a hang. Its screen size, '
     'the image decode sizes (S68 uses 132x176 at the matching code), its bar heights (56/32/34) and the '
     'centring of the picture and its overlay icons on 240/320/232 are changed to SE89 values. Zoom (centre '
     'key) has its own 240x320 screen size (A07E69E4) and the same data abort.',
     [(0xA073C574, 0xA073C57C), (0xA0CFBB24, 0xA0CFBB24), (0xA0D060C8, 0xA0D060C8), (0xA07A010C, 0xA07A010C),
      (0xA07A0154, 0xA07A0154), (0xA07B92E4, 0xA07B92E4), (0xA07B1420, 0xA07B25BB), (0xA07B25C9, 0xA07B2704), (0xA07B272C, 0xA07B28FF),
      (0xA07B2A40, 0xA07B2A50), (0xA07B33C9, 0xA07B9F1B), (0xA07E69E4, 0xA07F8F78)]),
    ('Theme preview (My stuff > Themes > theme > Preview)',
     'The preview (pph/pphui_wid.c, A07B9F64) plays the theme\'s preview_animation in an animation widget '
     'whose rect the GUI sets to the EL71 main area 0,56,239,287 (A07B9ECC). The widget centres a picture '
     'smaller than its rect, so the 64x64 S68/S75 preview was centred on y 38..287 and drawn at y 131, '
     'over the softkey bar and off the screen. The rect is now the SE89 main area 0,38,131,153: the '
     'animation is centred in it as on S75.',
     [(0xA07B9F1C, 0xA07B9F20), (0xA07BA034, 0xA07BA034)]),
    ('Video playback (My stuff > Videos)',
     'mediaplayer/widget/mediadv_main.c (A07B2848) places the elapsed and total time at y 256..286, the '
     'row above the EL71 softkey bar, and the video in y 56..250 of the main area. On the 176 px screen '
     'the time row was off the screen and the video was drawn 57 px down, over the softkey bar. S68 has '
     'no video files to compare with; the S75 media player has the same layout (counter row under the '
     'header, time row above the softkeys), so the EL71 values are mapped into the SE89 main area '
     '(x * 132 / 240, y 56..288 to 38..154). The progress bar between the times is a RECT table in '
     '01_layout_rects. The status row icons (volume, play state; A07B3090..) and the state icon in the time '
     'row (A07B32A0) are placed at fixed EL71 x/y and are mapped the same way. The track list of the music '
     'player has an explicit y 83 and height 168 (A07B1408), which put its rows over the time row. '
     'With the EL71 values, playing some files (Sounds\\Ringtones\\Barbershop - Ring Ring Ring.aac) took a '
     'data abort and the player hung.',
     [(0xA07B1408, 0xA07B1414), (0xA07B2714, 0xA07B2728), (0xA07B2900, 0xA07B298F), (0xA07B2991, 0xA07B2A3C),
      (0xA07B2B98, 0xA07B2B98), (0xA07B3090, 0xA07B33C8)]),
    ('Stopwatch (romized Java com/siemens/mp/app/stopwatch)',
     'Extras > Stopwatch is the S75 Java app (the bytecode is the same apart from constant pool indices) '
     'except for the counter font: a static helper (A02C5158) returns Font.getFont(64, BOLD, MEDIUM) for the '
     'counter, where S75 has getFont(64, PLAIN, LARGE). The JVM maps Java fonts to native fonts the same way '
     'on SE89, S68 and S75 (A0B8E490, table A0C5C3D8 +0x8C: MEDIUM 4/5, LARGE 0/1), so SE89 drew the counter '
     'in native font 5 (15 px bold) and S75 in font 0 (23 px). The case now asks for LARGE PLAIN; the S75 '
     'code is one byte longer, so the case returns the font directly. The constructor centres the split '
     'list below the 34 px counter area in the canvas height, which includes the 22 px header: '
     'rows = (h - 34) / 15 - 1, y = 34 + (h - 34 - 15 * rows) / 2, height 15 * (rows - 1). With S75 h 154 '
     'this is y 41 with 6 rows; SE89 h is 138 (the 16 px icon bar), which gave y 48 (a 14 px gap under the '
     'line, S75 7 px) and 4 rows. Without the - 1 SE89 gets y 41 and 5 rows that end at the softkeys. The '
     'scrollbar (x 129..131) and the row text (x 14..118) are where S75 has them.',
     [(0xA02C4EC0, 0xA02C4EC0), (0xA02C517C, 0xA02C517C)]),
    ('"Please wait" panel (romized Java com/siemens/mp/lcdui/PleaseWait)',
     'Organiser > Time zones showed a Java IllegalArgumentException. Its "Please wait" panel appends a '
     '58x154 icon box at y 6 (A02C175A), and Panel.append (A030D37C) throws when an item does not fit in '
     'the panel: 6 + 154 is more than the 116 px SE89 main area. The panel is the small popup RECT '
     '(0,56,131,135; see GUI definitions), which Panel.append takes as 79 px high. The icon is an ImageItem of '
     'the theme wait animation, the same 4-ball GIF the native wait popup draws (24x80 in the S68 themes, not '
     'a PIT picture). The item draws it at full size only when the item is as high as the picture, else at half '
     'size. When the popup RECT shrank from the main area to 0,56,131,135, a 32x85 box at y 3 no longer '
     'fitted: Panel.append threw, PleaseWait caught it and showed the panel without the balls (PhotoEditor, '
     'My stuff > picture > Options > Edit). Now the item is 32x80, as the native wait popup icon box, appended as '
     '32x79 at 4,0 (the bottom picture row is transparent). The balls are at x 13..29 as in the native popup '
     'and 2 px lower (y 58; 0 is the lowest the panel allows). The text rows are those of the native wait popup '
     '(one line at y 32, rows 18 px apart) at x 37 with the 82 px wrap width of S68 popups. The rows of the '
     'variant without icon (A02C1B68) are scaled by 0.55.',
     [(0xA02C1742, 0xA02C1C77)]),
    ('Time zones (romized Java com/siemens/mp/app/worldclock)',
     'The Java app is the S68 one with EL71 art: the zone x values (WorldClockCore zone list) are in S68 map '
     'units in both firmwares. WorldMap draws the map at the canvas top, scrolled so that the zone is at x 63, '
     'the zone overlay (clipped to the middle of the screen) and the cross of the selected city, then the UTC '
     'row (zone offset and time) and the city list (ListManager, rows of the small font height, the same code as '
     'S68) from map height + 18 to the canvas bottom. SE89 had the EL71 240x130 map scaled to 132x72 with the '
     'cities on EL71 positions, a 24 px white UTC band that covered the top 6 px of the list (only the selected '
     'row and half of the one above were readable), the list top at map height + 24 (A030DD05) and the 10x10 '
     'EL71 cross. Now: the S75/S68 144x71 maps (pictures 1606..1643, icons.py MANUAL), the S68 city positions '
     '(Zone, A02C5258; two iconst x 4/5 where S68 has 6 stay 5), the S68 7x7 cross (clinit pixel array '
     'A030DA66), the overlay clip x at width / 4 as on S68, the UTC row 71..89 with the text centred at y 75 '
     '(fixed values: the map picture is 71 px high) and the list from y 89, as on S68 16 px lower. '
     'The title is "Time zones" padded with spaces up to the time (A030B07C), measured against the canvas width '
     'minus the header icon picture width and a margin string, which came out at about 2 spaces more than the '
     'room right of the SE89 header icon: no space was added and the time ran into the title. The room is now '
     'width - 24, which with the margin is at most the 104 px from the title x 28 to the screen edge; "Time zones '
     '05:21" (106 px in the header font) does not fit, so the title is shortened with "..." ("Time zo... 05:21"), '
     'as S75 does in 12 h mode. S68 has room for both because it draws the time in a smaller font.',
     [(0xA02C5258, 0xA02C5DEF), (0xA030A982, 0xA030AB1E), (0xA030B135, 0xA030B135), (0xA030DA66, 0xA030DCAF),
      (0xA030DD05, 0xA030DD05)]),
    ('Media player "Refreshing database" popup',
     'The popup is the small popup (STD_GUI_DEFINITIONS small popup RECT) with children from a template at '
     'A08B47B4, in EL71 pixels relative to its 219x169 popup: text, hourglass animation at x 85, progress bar '
     'at y 149. In the SE89 popup the hourglass was against the right edge and the progress bar under the '
     'popup. Laid out as on S75 (text at the top, hourglass centred under it, progress bar under the hourglass); '
     'the hourglass picture is drawn 29 px below its rect top, so the rect starts higher. The positions are '
     'relative to the popup, which is now 0,56 (the inside of the theme popup frame, see GUI definitions) '
     'instead of 6,46, so they are -6 and +10 more than in that layout and the children stay where they were '
     'on the screen (the text 2 px lower, at the popup top). The hourglass frames are PIT 1318..1323 (list '
     'A08B4898), drawn at the rect top: all six are S75 26x87 pictures with the glass at rows 29..50 '
     '(tools/icons.py MANUAL, as S68/S75 draw theirs). Before, two were scaled EL71 art and four were cut to '
     '52 rows around their own picture, so the glass sat 11..29 px below the rect top and jumped between '
     'frames.',
     [(0xA08B47B4, 0xA08B4820)]),
    ('Wait popup icon box',
     'Icon popups built by A0A2F94A take their icon box {w, h} from +0x120 of a popup style. In all nine '
     'styles it is the EL71 58x154. The wait popup (A0958BB2: Settings > Network > Network info, styles '
     'A0C41E2C / A0C41D04) centres the box on the popup, so in the 116 px SE89 main area it reached y 171: '
     'its background was a dim box over the left softkey, the 4-ball animation stuck out of the popup frame '
     'and "Please wait" wrapped in the 50 px left next to the box. 32x80 is the feedback dialog box width and '
     'the S68 box height (the animation is 78 px); the text follows at x 43 as on S68. The popup itself is '
     'the small popup RECT, 0,56,131,135 (see GUI definitions): the box fills its height.',
     [(a, a) for a in (0xA084F51C, 0xA084F644, 0xA0879ED0, 0xA0C41E24, 0xA0C41F4C, 0xA0C4229C, 0xA0C8D8C4,
                       0xA0CBC1AC, 0xA0CBD364)]),
    ('"Keypad locked" message',
     'The message is built from templates (A0853278.., A0853478.., A0C426B4) with absolute EL71 rects: the '
     'key picture in (10,45,239,319), "Keypad locked" from x 60 (cut at the right edge), the hint from y 173 '
     '(drawn over the key). Placed as on S68: key at the left of the main area, "Keypad locked" right of it, '
     'the hint centred under them.',
     [(0xA0853278, 0xA08534EC), (0xA0C426B4, 0xA0C426D0)]),
    ('Media player: no progress bar before the total time is known',
     'The audio and video players share the time row layout (A07B2848). While the total time is not '
     'known yet ([[obj+0xA4]+0x20] = 0) it shows one time centred (EL71 86..152), over the bar (96..153), '
     'and the bar is drawn from its own flags, so for a frame or two after starting a track the time '
     'overlapped the bar. MIDI files have no bar and show the centred time, as on S75. The bar check at '
     'A07B2990 now branches to a 14-instruction ARM stub at A12FFF00 (free flash, see '
     'doc/free_space.md) that also requires a known total, otherwise it sets an empty bar rect '
     'as the original code does when the bar is off.',
     [(0xA07B2990, 0xA07B2990), (0xA12FFF00, 0xA12FFF00)]),
    ('Messages: Capacity at a 14 px line pitch',
     'Messages > Inbox (also Draft, Sent, Outbox) > Capacity is a text view (A0D81064) with labels in '
     'font 4 and values in font 5, both 15 px high, and no line gap, as on S68. The SMS tab has 8 lines, '
     '120 px, but the main area is 116 px, so the view scrolled by one line and showed a scrollbar. The '
     'user chose a 14 px pitch for this screen only: each line keeps its 13 px of text and one of its two '
     'blank rows. The text gets the line-gap code E029 with the value FFFF (-1) at its start; the text '
     'layout keeps that gap for the following lines, so all 8 lines fit (the last ends at y 149) and the '
     'scrollbar goes. The view builds its text in one of four variants: 1 (A0D80BBC) for the folders, '
     'SMS or e-mail tab, 2..4 for the message archive, text templates and MMS templates. Only variant 1 '
     'gets the code: the variant compares (A0D8108E) now set r0/r1 once, which leaves room for variant 1 '
     '(A0D810D8) to call a 14-instruction Thumb stub at A12FFF40 (free flash, see doc/free_space.md) through '
     'a literal (A0D810EC); the stub appends E029 and FFFF to the text and then calls A0D80BBC. Variants '
     '2..4 keep the 15 px pitch.',
     [(0xA0D8108E, 0xA0D810D8), (0xA12FFF40, 0xA12FFF40)]),
    ('Dialer over the wallpaper',
     'S68 and S75 draw the dialer over the wallpaper: the date and clock row (white, at the idle place) '
     'right under the icon bar, then the number. EL71 GUIs paint their regions with the theme pictures '
     '(A095F972), and a GUI without a header item gets the headline picture in the header region '
     '(A095F378, picture slot 1). The dialer has no header item, so on SE89 its date row sat in a white '
     'band with the header line under it, over a white body. The idle avoids this with A095FF0E, which cuts '
     'the wallpaper into pictures for the icon bar, header, main area and softkey regions of a GUI (+0x5C, '
     '+0x64, +0x6C, +0x74) that the region drawing uses instead of the theme. The dialer ghook (A066569A) '
     'case 1 (opening) now calls an ARM stub at A12FFF70 (free flash, see doc/free_space.md): it does what '
     'case 1 did (SetCpuClockHi, A0665202), then, if there is a wallpaper (GetCanvasBufferPicPtr(0), not '
     'the placeholder A05C5F80 checks for), calls A095FF0E for the dialer GUI and for its number edit GUI '
     '([gui+0x90]), which paints the same regions after it. The icon bar picture is freed again, so the '
     'icon bar keeps the theme picture as on the other SE89 screens: the icon bar picture is one global '
     'that every GUI sets when it draws, and the idle under the dialer redraws on the minute and sets its '
     'own 1x1 placeholder, which turned a wallpaper icon bar white until the dialer redrew. The pictures are '
     'freed with the GUI (A095E92A). The date row RECT is the idle one (01_layout_rects).',
     [(0xA06656BC, 0xA06656BC), (0xA12FFF70, 0xA12FFF70)]),
    ('Dictaphone and voice recording playback',
     'The dictaphone (Organiser > Dictat.machine, Extras > Sound recorder) lays out its record screen from '
     'the template A08B4E40 with absolute EL71 rects: the label, the elapsed/total times and the progress '
     'bar were at y 196..276, below the screen, and the reels animation (A07F8F40, frames A08B91A8) is '
     'placed at a fixed y 111, over where they now are. The S68 template (A041A28C..) has the same items at '
     'y 112..150, which fall in the SE89 main area as they are; the reels are moved to y 58 (S68 42 + 16 '
     'for the icon bar). Playing a recording opens the media player without a track list: its wave '
     'animation is centred at (128 - h) / 2 + 82, which on SE89 covered the file name row (120..132) and '
     'the time row; it is centred in 52..119 instead, between the status row (38..51) and the name (120..132), '
     'as on S68. The wave frames (Options > Show animat.; PIT 1108..1116, list A08978CC) are all S75 124x68 '
     'pictures (tools/icons.py MANUAL), which fill that area. The player (A07B2540) places the animation and '
     'repaints its background over one rect of the first frame\'s size: with seven frames scaled EL71 121x50 '
     'and two S75 124x68 ones, the taller frames left their lower rows (y 112..123) on the screen. '
     'The player has three more animations (A07B3B2C sets the mode, the frame count and the first frame\'s '
     'size): mode 2, online media (rtsp: streaming), 1119..1121 (A08978F4); mode 3, 1127..1129 and picture 1 '
     '(A0897904); mode 4, 1122..1126 (A0897918). No caller sets mode 3 or 4. Their frames are all S75 '
     '101x36 pictures now (they mixed scaled EL71 121x50 and S75 101x36 ones). The 4th frame of mode 3 was '
     'picture 1, a 7x16 red X (EL71 too); it is 1126, phone and server without an arrow, as the other frames '
     'of that list show them.',
     [(0xA08B4ED4, 0xA08B4F50), (0xA07F8F88, 0xA07F8F88), (0xA07B25BC, 0xA07B25C8),
      (0xA0897910, 0xA0897910)]),
    ('PIN and phone code entry',
     'The code entry (Settings > Security > PIN codes, phone code) draws four balls and the prompt from '
     'RECTs {s16 x, y, x2, y2} in data: the area at A08530E4 (EL71 9,89,239,319) and the prompt next to '
     'the balls at A082FF1C and A082FF58 (EL71 79,89,239,319). With the EL71 values the balls ran from '
     'y 88 under the softkey bar and the prompt was low. S68 has the same RECTs (A0A15068 10,44,131,175; '
     'A03DCAD4 44,54; A03DCD10 38,66); they are used 16 px lower for the icon bar, and the prompt starts '
     'at x 44, y 62 next to the first ball, because the SE89 balls are 17 px wide (S68 14).',
     [(0xA08530E4, 0xA08530E4), (0xA082FF1C, 0xA082FF1C), (0xA082FF58, 0xA082FF58)]),
    ('Symbol table of the native editor',
     'The "Symbols" popup (* in Notes, Contacts and other native editors; A0A25A40) lays its grid out from '
     'its popup rect, the STD_GUI_DEFINITIONS popup RECT that popups with a header get (A095ECDC), whose top '
     'is the top of the title. EL71 skips its 32 px title with y1 + 34; the rect is the S68 one for these '
     'popups (0,41,131,150 in SE89, see the GUI definitions) and the grid starts at y1 + 19 as on S68. The '
     'font was the EL71 default edit font [A0C60F78] = 4, a 15 px thin font, in cells 12 px high (6 rows in '
     '74 px), so the glyphs were cut at the bottom and ran into each other; it is font 5, the bold 15 px '
     'one, as on S68 (font 5). The column count lost the EL71 "- 1" (S68 has none) and the cell is the row '
     'pitch less 1: 10 columns of 13 px and 15 px rows show all 50 symbols at once as on S68 and S75. The '
     'scroll bar starts at the grid top instead of y1 + 32.',
     [(0xA0A2582C, 0xA0A25832), (0xA0A2593C, 0xA0A2593C), (0xA0A25984, 0xA0A25984), (0xA0A25A8A, 0xA0A25A8A),
      (0xA0A25B26, 0xA0A25B26)]),
    ('Scrollbars of lists and text views',
     'One scrollbar widget (draw A0A34400, S68 A0899594: the same code) is shared by menus and lists, text '
     'views, the symbol table, the contact view and the scrolling text screen. EL71 draws its track 2 px '
     'wide at x + 1 and its thumb 4 px wide from x, in a 4 px column at the right of the view; S68 draws a '
     '1 px track at x + 1 and a 3 px thumb in a 3 px column. With the EL71 widths the SE89 lists had the '
     'track at x 129..130 and the thumb at 128..131 (S68 130 and 129..131). The draw code takes the S68 '
     'widths, and each view that places the scrollbar at x2 - 3 (4 px) or x2 - 4 puts it at the S68 '
     'x2 - 2 or x2 - 3; where the view narrows its content for the scrollbar it is narrowed by the S68 '
     'amount (3 instead of 4 px). Menus and lists do not narrow their rows for it (the selection ends at '
     'x 125 with or without one, as on S68). The contact view takes its scrollbar RECT from a template '
     '(see the contact view section); with the S68 widths it draws the S68 bar there.',
     [(0xA0A344D6, 0xA0A344D6), (0xA0A3450C, 0xA0A3450C), (0xA0A34534, 0xA0A34534), (0xA095BCCC, 0xA095BCCC),
      (0xA0961DF8, 0xA0961DF8), (0xA0961E18, 0xA0961E18), (0xA0A25988, 0xA0A25988), (0xA0A25A58, 0xA0A25A58),
      (0xA0A2DE7C, 0xA0A2DE7C), (0xA0A2DEC4, 0xA0A2DEC4), (0xA0B0051E, 0xA0B0051E)]),
    ('Calendar month, week and day views',
     'The calendar (S68 module A04C5xxx/A04DCxxx/A04DExxx, the same code with other constants) drew '
     'the EL71 grid: 30x24 cells from x=28, the day view hour lines 36..238 from y=56 down to 287 and '
     'the week view with 30 px day columns. The month grid takes the S68 table (A0C6C600: column x '
     'bytes, cell size, header rect, six week rows) and the cell, day name and week number '
     'immediates; x values are S68\'s, y values S68 + 16 because the icon bar takes 16 px above the '
     'header. The day view computes its hour rows as area height / font height from 231 (EL71 56..287) '
     'and resets the first row y to 56 on every refresh (A0B2A7DC), both now from the main area 38..153. '
     'The week view sets its grid top (2 font rows + 58) and bottom (234) in A0B2B0F8 and its refresh '
     'copy; S68 uses 0x18 and 0x7A. Font ids (EL71 8, S68 0xB) stay EL71\'s. The month and week views '
     'draw a line under the grid (A0B2874C; EL71 y 235, S68 123 = the bottom of week row 6); it was at '
     'S68\'s 123 without the icon bar, so in the month view it ran through week row 5 with row 6 below it, '
     'and in the week view it crossed the hour rows. It is at 139, under row 6 (125..139) and the week grid. '
     'The redraws clear the main area (A0B28C34 day view, A0B292F8 month/week view) and the week and day views '
     'start their rows at its top; these were EL71 56..287 and are 38..153. '
     'The week view entry bars (A0B2B560, S68 A04DEA1C) kept the EL71 day x 27 + 30 d, 29 px wide, so '
     'they were drawn from x 27 on and the bars of Thursday to Sunday off screen; they take the S68 16 + 16 d, '
     '15 px wide, with the mark for more entries than fit at x + 10, 5 px wide. The week view day names '
     '(table A0C88F70) were the 1-letter month view ones; they are the ids of the S68 week view table '
     '(A0783E1C), which EL71 has with the same meaning ("Mo Tue We Thu Fri Sat Sun"; S68: "Mo Tu We Th Fri Sat '
     'Su"). '
     'The day numbers were 3 (2 digits) and 4 (1 digit) px right of S68\'s, the 1-digit ones and the last '
     'column\'s past the right edge of their cell. A0A85F0C (S68 A04C58D0) builds each week row as one '
     'string: per cell an x position char 0xE300 + x, x = the column table byte (S68 17 + 16 c) + an offset '
     'by the number of digits, then the number. EL71 adds 9 for 1 digit and 3 for 2 digits, 13 for an empty '
     'cell and another 9 for a 1-char string; S68 adds 5, 0, 11 and 5 (on S68 the 2-digit branch sets no '
     'offset and keeps the 0 set for each cell). With the S68 offsets the numbers sit as on S68: 2 digits 2 px '
     'from both cell edges, 1 digit 7 px from the left, in all cells including today and the selected one. '
     'Rows, header letters and week numbers were already at S68\'s positions.',
     [(0xA0A85F82, 0xA0A8603A), (0xA0A861B2, 0xA0A86306),(0xA0C6C600, 0xA0C6C680), (0xA0B28F64, 0xA0B294FE), (0xA0B29A4E, 0xA0B2A7DC),
      (0xA0B28758, 0xA0B2875E), (0xA0B28C48, 0xA0B28C50),
      (0xA0B2B120, 0xA0B2B188), (0xA0B2B564, 0xA0B2B8B2), (0xA0C88F70, 0xA0C88F70)]),
    ('Java DateField widget (Extras > Date calculator)',
     'The romized Java DateField (com/siemens/mp/ui/widgets/DateField) is a native widget around a date '
     'editor (A0BA1xxx, S68 A09A7xxx). Its size method (A0BA2008, S68 A09A809C) is the one function of the '
     'widget that differs from S68: EL71 makes the widget the larger of the date text and the label width '
     '+ 16 px wide and font height + 20 px high and places it by the item layout, so on SE89 the date of the '
     'Date calculator sat at the left (x 10) and the From:/Until: rows were 33 px apart. S68 takes the whole '
     'available width (the editor centres the date in it: x 34 on S68 and S75) and font height + 4. The EL71 '
     'function now stores the available width (the pushed r2) and font height + 4. The Java code of the Date '
     'calculator is the same as S68\'s apart from constant pool indices.',
     [(0xA0BA2072, 0xA0BA2084)]),
    ('Calendar month view: entries of the selected day',
     'Under the month grid S68 lists the selected day (A04DC8B4): a holiday row if the day has one, then '
     'the entries as "start-end description", 14 px rows from y 124 below the line at 123, at most 2 rows. '
     'S75 does the same. EL71 (A0B28768) has the same code with its 240x320 values: rows from y 236, which '
     'is below the SE89 screen, so the space under the grid stayed empty. x values are S68\'s, y values '
     'S68 + 16; the SE89 main area ends where S68\'s does, so below the line at 139 there is room for one '
     'row (140..153) and the list shows at most one row (the holiday row, or the first entry). The row '
     'height is S68\'s 14 px, so the first row starts right under the line (S68 leaves 1 px). Font ids '
     'stay EL71\'s as in the grid.',
     [(0xA0B2879C, 0xA0B28A2E)]),
    ('Organiser entry detail (calendar entry, task, reminder)',
     'Opening a calendar entry or a task, and the ringing calendar reminder, show one view (items built by '
     'A09A3762, laid out by A09A2FBA; S68 A0494DFA): date, times, category picture, description and alarm '
     'line, each centred, one below the other. The layout puts the items from y 56 and spreads the height '
     'left before y 286 (0xFF + 0x1F) evenly as gaps between them; if they do not fit, the description '
     'gets half its height. With the EL71 values on the 176 px screen the 230 px of EL71 main area made '
     'the gaps so large that the picture fell under the softkeys and the description and alarm line were '
     'off the screen. S68 lays out the same items from y 22 to 152; SE89 uses y 38 (S68 + 16 for the icon '
     'bar) to 152, where S68 ends too because the softkey bar is at the same y. The x values (centring '
     'width, description width, the start - end time row, the empty item parked at the bottom right) are '
     'S68\'s. The category picture comes from a big or a small picture set, chosen by whether the picture '
     'and 5 text rows fit in the main area (EL71 231 px, S68 131); S68\'s value is used. '
     'A task with a due date has six rows on S68 and S75 (date, time, priority, picture, description, '
     'alarm), 129 px from the header to the softkeys with no gaps; in the 114 px of SE89 the free height '
     'became negative, wrapped to a huge gap and every item was drawn below the screen (empty view). The '
     'date and the time now share the first row ("2026-12-05 07:39", the format a calendar entry over '
     'several days uses, A09A3676 with flags 0) instead of item 4 and item 5, so a task has the five rows '
     'of a calendar entry. This is the one difference from S68 in this view.',
     [(0xA09A2F80, 0xA09A330C), (0xA09A3822, 0xA09A3832)]),
    ('Screensaver',
     'The picture screensaver is centred in an EL71 area (0,0,240,286) from templates A08784B8.., so the '
     '132x176 theme picture was drawn at 54,55 and mostly off the screen; the area is the whole screen as '
     'on S68. The operator name, which the default screensaver ("Designed for life") shows at the bottom, '
     'was in EL71 rects at y 291..319 (A0878508.., right of the bottom left icon A087855C..), below the '
     'screen; it is at the bottom as on S75 (glyphs at y 162..173, centred; from x 10 next to the icon). '
     'The two words after the font in these templates are 0, 1 on EL71 (white text with a drop shadow) and '
     '1, 0 on S68 (A04093E8..) and S75 (A043ACB8..), which outline the text: SE89 has the S68 values. '
     'The analogue clock draws its dial from the screen size but its hands from the EL71 '
     'height: minute hand (248.0 - top) / 2 - 41 = 83 px on a 53 px dial (A0710548); 248.0 -> 164.0 gives '
     '41 px (EL71 proportions), the hour hand is 0.6 of it.',
     [(0xA08784B8, 0xA08785A0), (0xA071070C, 0xA071070C)]),
    ('Idle alarm and reminder icons',
     'A05C31A6 draws the alarm and reminder status icons left of the idle clock: x = row x2 - time width - '
     'icon width - 1, the reminder icon left of the alarm icon. EL71 centred the icons on the row height and '
     'cleared a 16 px box behind each; S68 (A02D4BC8) puts them at the row top - 1 and clears 14x14, the size '
     'of the S68/S75 icons. With the scaled 11 px EL71 alarm icon the 16 px box reached into the first digit of '
     'the clock. The icons take the S68 formulas (row top - 1; x as in EL71; a reminder icon without an alarm '
     'icon 2 px further right): with the date and clock row at the S68 place (01_layout_rects) the icons and '
     'digits are where S68 has them, in 12 h and 24 h mode.',
     [(0xA05C3226, 0xA05C3398)]),
    ('Idle after a missed event',
     'After a missed event (an alarm that rang until it stopped, a missed appointment) the idle (A05C33BC) '
     'lists the missed events above the softkeys ("1 other event" with the event icon 600, up to three '
     'lines) and A05C3F90 puts a picture over the left softkey area (the mailbox with a flag, 661, whose '
     'key opens the missed events Inbox). Both used EL71 y values: the lines are moved to the row by '
     'A05C317C, at y 255/223/191 (the bottom line first), and the softkey picture was drawn at '
     '6,291 with the wallpaper cleared behind it in 1,291,107,319, all below the 176 px screen, so the left '
     'softkey was blank (only its key worked). The lines are at y 134/116/98, the bottom one with its text '
     'where S68 has it (glyphs y 136..147), and the row icon, which A05C2F1C drew at the row y + 6, is at '
     'the row y as on S68 (icon y 134). The softkey picture area takes the S75 values (A02FFBD2..A02FFCC6, '
     'S75 has the same 55x15 pictures; S68 draws its smaller ones at y 160): rect 1,158,58,175, picture y '
     '158, the second picture (1) at 56,164.',
     [(0xA05C2FCE, 0xA05C2FCE), (0xA05C318C, 0xA05C3194), (0xA05C39EE, 0xA05C39FA), (0xA05C3FA8, 0xA05C4110)]),
    ('Idle timer rows with the keypad locked',
     'A running countdown (icon 487) and stopwatch (icon 633) show their time on the idle (A05C33BC, '
     'A05C2F1C draws the rows). With the keypad unlocked the rows keep their own y and are where S68 has '
     'them. With the keypad locked (IsUnlocked() = 0) the idle moves them to the bottom, over the empty '
     'softkey bar: the stopwatch row to y 293 and the countdown row to 293 - n * 32, n = 6 - its row - '
     '1 or 2 (A05C37AC), so on SE89 both were off the screen. S68 (A02D50F2..A02D51E0) uses 161 and 161 - '
     'n * 18, its 18 px idle row pitch. SE89 takes the same values: the icons and digits are where S68 '
     'has them to the pixel (with 159 they were 2 px higher).',
     [(0xA05C37B6, 0xA05C37B6), (0xA05C387A, 0xA05C387C)]),
    ('Alarm clock ringing',
     'The ringing alarm screen (GUI A08785C4, created by A07109B4) has an animation item with its own RECT '
     'and two text items ("Alarm clock" and the alarm time) with an absolute row y, all in EL71 '
     'coordinates: the animation was drawn at y 100 and the two text rows (190, 220) below the softkey bar. '
     'S68 has the same GUI data (A04094B0..) with its values; SE89 takes them moved down by the icon bar.',
     [(0xA08785F8, 0xA0878674)]),
    ('Progress popup bar (theme activation)',
     'Activating a theme shows a "Please wait..." popup with a progress bar item built from the template '
     'A0897EA0, whose RECT is the EL71 212x26 bar 13,103,224,128. The popup layout (A0A304C4) takes the '
     'item\'s size from its RECT and centres it under the title; in the SE89 popup the bar came out as '
     '7,110,125,98, with y2 above y1, so it stayed an empty box and its fill '
     'was never drawn. S68 has the same template at A0416A14 with 7,58,122,72, the size of the '
     '116x15 theme progress bar picture; it is used with y + 16 for the icon bar (the layout only keeps '
     'the size). The bar now fills from the left as on S68, centred in the popup body (y 97..111; S68 89..103 '
     'with its taller body).',
     [(0xA0897EA0, 0xA0897EA0)]),
    ('Progress bar widget (Java download "Connecting...", Java Gauge)',
     'The Java download screen (My stuff > Games > game > Options > Update, or a .jad whose jar is on a '
     'server; built by A0AD1DE0) is a list of four items with a 10 px gap: the name/vendor/size text, the '
     'time text, a progress bar widget (A0B0073E, class A0C7A190) and the "0 %" text. The widget asks for '
     'an item height of 32 (size hint A0B00BFE) and draws the bar 3 px inside it (A0B00A0A), a 26 px bar. '
     'The texts sat where S75 has them (+16 for the icon bar), but the tall bar pushed "0 %" to y 145, '
     'half under the softkeys, and the screen scrolled. S68 (A0931726, A09314DA) and S75 (A0AD06E2) have '
     'an item height of 14 and a 2 px inset, a 10 px bar; SE89 takes those values. The bar is now at '
     'y 114..123 and "0 %" at y 127 (S75 98..107 and 111, + 16), with no scrollbar. S68 fails a download '
     'at once in the emulator ("Network connection lost during download"); S75 stays on "Connecting..." '
     'as SE89 does, so S75 is the reference. The empty bar is drawn in a near-white colour as on S68 and '
     'S75; on the white body of the SE89 Siemens Mobile theme it does not show (it does on SE89 Grid). '
     'The Java Gauge in a Form uses the same widget and was 8 px; it is now 10 px as on S68.',
     [(0xA0B00A3A, 0xA0B00A3C), (0xA0B00C78, 0xA0B00C78)]),
    ('"Send..." menu (My stuff > file > Options > Send...)',
     'The send menu (MENU_DESC A087A14C, built by A071E050) gives each of its 14 items (the code hides the ones '
     'that do not apply) the icon array A0C425D4 and has the menu flag 0x1. The rows then reserve an icon '
     'column and the 4 px gap after it (A0A32D58, list style +0x40) without drawing an icon: "Via MMS" started '
     'at x 26. S68 has the same menu (A0409AD8, same items and text ids) with no item icons and flags 0x48, '
     'and its text starts at x 9; these are the S68 values. Clearing only the flag (icons kept) drew the rows '
     'above the popup header.',
     [(0xA087A164, 0xA087A164), (0xA087A1A4, 0xA087A310)]),
    ('GUI definitions (STD_GUI_DEFINITIONS) and screen RECTs',
     'The firmware\'s table of GUI metrics: margins, popup RECTs, list style paddings and item width, '
     'bar metrics with the softkey bar height. Values are the S68 table (A0A152D4..), with the popup tops '
     'moved below the icon bar. The list style\'s last three values are EL71-only right margins. EL71 '
     'gives popups with a header its first popup RECT and S68 its full-width one (A095ECDC, S68 A0803B8E), '
     'so the first EL71 RECT takes the S68 full-width values. Popups without a header get the EL71-only '
     'small popup RECT; like the S68 popup RECT it is the inside of the frame of the theme popup picture, '
     'which is centred on it and drawn over the empty rows around the frame (20_themes_132x176). Feedback '
     'dialogs centre their content in it; text popups (Java permission prompts, A0AF0A00 with the '
     'scroll-text GUI A0AFF922) start their text at its top.',
     [(0xA0C429AC, 0xA0C429FC), (0xA0C42A04, 0xA0C42A27), (0xA0C42A29, 0xA0C42C2C), (0xA0C5E1D8, 0xA0C5E1F8)]),
    ('Menu search field',
     'Menus with a search (main menu > Options > Search, the Menu index) show a field at the bottom of the '
     'main area: the theme search field picture (slot 12, 120x20, a magnifier box and a white field) at '
     'x 6..125, y 134..153 as on S68 and S75. The typed text goes into a canvas from field x + the inset at '
     '+0x14 of the search field config A0C42A14 (A0A2EC3C). EL71 has 35, for its 220x32 picture with a wider '
     'magnifier box, so the text started at x 42, 15 px into the white field. S68 and S75 start it at x 29, '
     '2 px after the magnifier box: the inset is 22. The list rows are 18 px from y 38, so the hidden sixth '
     'row (y 128..145) was drawn as well and the field covered it from y 134: the top glyph row of its text '
     '(y 133) stayed visible as a 4x1 mark (S68 rows put the hidden row\'s glyphs at y 135, under the field). '
     'Menu_Draw (A095BBF8) draws the item widgets in a loop (A095BED0..A095BEFE) and the field after it '
     '(A095BAB6). The loop\'s header/softkey checks and its draw call now go to a Thumb stub at A12FFE00 '
     '(free flash, see doc/free_space.md) that does the same and also skips an item whose RECT ([item]) has '
     'its centre at or below the top of the shown search field ([gui+0x1A4], shown when [field+0xA8] != 0; '
     'its RECT [field]) and starts above the field bottom. The scrollbar and the separator rows overlap the '
     'field as well but have their centre above it, so they are still drawn. y 128..133 keep the list '
     'background, the field is unchanged (y 134..153).',
     [(0xA0C42A28, 0xA0C42A28), (0xA095BEE4, 0xA095BEE4), (0xA12FFE00, 0xA12FFE00)]),
    ('Scrolling text screen margin',
     'The scrolling text screen (redraw A0AFF434; Messages > Inst. message welcome text, Settings > Phone '
     '> Identity no. and other text pages) starts its text at a left margin from STD_GUI_DEFINITIONS +0x34 '
     'when its rect starts at x 0 (A0B0003A). EL71 has 0 there, S68 2 (+0x24 of its shorter table), so '
     'the text started at x 2 where S68 and S75 have x 4. The STD_GUI_DEFINITIONS margins at the start of '
     'the table are not read by this screen.',
     [(0xA0C42A00, 0xA0C42A00)]),
    ('Scrolling text popups: text inset',
     'Popups without a header get the small popup RECT, which spans the screen width (0,56,131,135, see '
     'GUI definitions). The scrolling text GUI takes its text x from A0B0003A (the rect x1, or the margin '
     'above when x1 is 0) and its width from A0B00056 (x2 - x1, 3 less next to the scrollbar, less the '
     'margin when x1 is 0), so the Java permission prompts wrapped their lines in x 2..131: the bold path '
     'line ("(0:/Pictures/Frames", "(0:/java/Mobipocket") ran over x 1..130, over the frame lines of the '
     'DeepBlue popup picture at x 4 and 127. S68 shows these prompts in its popup RECT 6,42,125,133, the '
     'text in x 6..125, and wraps the path inside it ("(0:/Pictures/Fra" / "mes/...)"). Both functions '
     'now call a Thumb stub in free flash at A12FFE7C (doc/free_space.md) through a literal: it reads the '
     'GUI rect (A0A2BF5A) and, when the rect starts at x 0 at the top of the small popup RECT, uses x 6 to '
     'x2 - 6 (6..125, the S68 x); otherwise it computes as before, including the scrollbar width 3 (S68 '
     'A0930B2A; this was the site A0B0007C, 4 -> 3, in the replaced code). Full-screen text pages '
     '(Identity no., Inst. message welcome text) start at the main area top and are unchanged. The lines '
     'keep the y of the prompt layout; their x is the S68 x to the pixel.',
     [(0xA0B0003A, 0xA0B0003A), (0xA0B00056, 0xA0B00056), (0xA12FFE7C, 0xA12FFE7C)]),
    ('Idle screen row tables',
     'Two tables of idle screen text rows {y, font, colours}; y mapped to the S68 rows. S68 draws the rows of '
     'its table (A03F7BD4) with the glyphs from y + 16, SE89 from y + 1, so the A0830830 rows are the S68 '
     'ones + 15: the operator name glyphs at y 46..57 as on S68 (they were 7 px higher).',
     [(0xA0852B00, 0xA0852F00), (0xA0830830, 0xA08308E0)]),
    ('Dialer number field by digit count',
     'The dialer picks one of four number field RECTs (1 to 4 lines, see 01_layout_rects) from the number '
     'of digits (A06651C6). EL71 switches at 8, 16 and 24 digits, the digits per line of its 240 px screen; '
     'with the S68 font 13 digits fit a line, so from 8 digits on the number sat one line too high (2-line '
     'field, y 64 instead of 77). The limits are the S68 ones.',
     [(0xA06651CE, 0xA06651DE)]),
    ('Device check > Keys and the Self-test keys step',
     '*#06# > Device check > Keys shows the keypad as one text (A0790B82): every key glyph, highlighted '
     'until it is pressed, is put at a column tab 0xE300 + x with x = column * 27 (A0790B3C), columns 2..6, '
     'so the keypad was 162 px wide and wrapped into a scrolling jumble at 132 px. S68 builds the same '
     'text with 15 px columns (30..90). The 8 text lines of 15 px are S68 + 16 px (y 38..157); the last '
     'line (the dashes, drawn at y 149..150) ends below the 116 px main area, so the view shows a '
     'scrollbar. S68 has no icon bar on this screen and fits the lines in 132 px.',
     [(0xA0790B48, 0xA0790B48)]),
]


def sites():
    L = g.layout(16)
    out = [(a, str(o), str(n), w) for a, o, n, w in g.code_sites(L)]
    out += [(a, f'{o:04X}', f'{n:04X}', w) for a, o, n, w in g.insn_sites()]
    out += [(a, o, n, w) for a, o, n, w in g.byte_sites()]
    out += [(a, str(o), str(n), w) for a, o, n, w in g.arm_imm_sites()]
    out += [(a, ','.join(map(str, o)), ','.join(map(str, n)), w) for a, o, n, w in g.data_sites(L)]
    return out


def main():
    all_sites = sites()
    used = set()
    twice = []
    for a, o, n, w in all_sites:
        secs = [t for t, _, r in SECTIONS if any(lo <= a <= hi for lo, hi in r)]
        if len(secs) > 1:
            twice.append(f'{a:08X} {w}: ' + ' / '.join(secs))
    if twice:
        raise SystemExit('sites in more than one section:\n' + '\n'.join(twice))
    lines = ['# 02_layout_code.vkp: hardcoded geometry in code and data', '',
             'Generated by `tools/gen_layout.py` (patch) and `tools/doc_layout.py` (this file). EL71v45 '
             'code and data hold the 240x320 layout as immediates and tables; each record changes one '
             'of them to the SE89 132x176 layout (16 px icon bar, 22 px header, main area y 38..153, '
             '22 px softkey bar). The values come from the matching S68v52 code where one exists '
             '(found with `tools/xmatch.py`, `tools/scanimm.py`, `tools/scan9.py`), and the S68 address '
             'is given in brackets. Decimal values are Thumb imm8 or ARM immediates; four hex digits are '
             'whole Thumb instructions; longer hex strings are bytes; comma lists are int32 data.',
             '', 'A value like 0xFF + 0x41 is two instructions (movs #0xFF; adds #0x41), listed as two '
             'records; the second becomes 0.', '']
    for title, why, ranges in SECTIONS:
        rows = [s for s in all_sites if any(lo <= s[0] <= hi for lo, hi in ranges)]
        if not rows:
            raise SystemExit(f'section {title!r} has no sites')
        lines += [f'## {title}', '', why, '', '| EL71 address | EL71 | SE89 | what |', '|---|---|---|---|']
        for a, o, n, w in rows:
            used.add(a)
            lines.append(f'| {a:08X} | {o} | {n} | {w} |')
        lines.append('')
    missing = [f'{a:08X} {w}' for a, o, n, w in all_sites if a not in used]
    if missing:
        raise SystemExit('sites without a section:\n' + '\n'.join(missing))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, 'w').write('\n'.join(lines))
    print(f'wrote {os.path.relpath(OUT, ROOT)}: {len(all_sites)} sites in {len(SECTIONS)} sections')


if __name__ == '__main__':
    main()
