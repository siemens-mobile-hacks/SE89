# el71v45_fixes_for_s68_hardware.vkp

One of the three initial patches (not made in this project; credits in the file: Evgr, Marie,
Allsiemens). Part of `SE89_initial.bin`. The Russian comments in the file are translated below.

| address | old | new | what |
|---|---|---|---|
| A063D73A | `adds r2,#0x41; movs r1,#0xF0` | `movs r2,#0xB0; movs r1,#0x84` | MMI layer: screen 240x320 -> 132x176 ("fix the screen size everywhere except Java, no colour mess") |
| A094FF38 | `movs r2,#0xFF; adds r2,#0x41` | `movs r2,#0xB0; adds r2,#0` | Java menu layer height 320 -> 176 |
| A094FF3C | `movs r1,#0xF0` | `movs r1,#0x84` | Java menu layer width 240 -> 132 |
| A0A19204 | `ldr r3,[r0,#0x18]` | `bx lr` | surface getpixel returns at once ("remove the crash at A0A1920E, in the media player") |

**Why:** EL71 creates its screen layers (MMI at A063D74C, Openwave at A08DC0B6, Java at A094FF4E)
with the 240x320 size of its display. On the 132x176 S68 display those layers overflow the screen
buffer ("search the xrefs of create layer, recalculate the screen width and height").

**Changed by SE89:** `02_layout_code.vkp` restores the getpixel at A0A19204. Disabled, getpixel
returns the surface address as the colour, which scrolling text uses as its background (olive or
purple boxes behind long list items and titles). With the SE89 screen surface at 132x176 the read
stays inside the buffer. The Openwave layer at A08DC0B6 is sized by `02_layout_code.vkp`
(A08DC09A..A08DC0A4).
