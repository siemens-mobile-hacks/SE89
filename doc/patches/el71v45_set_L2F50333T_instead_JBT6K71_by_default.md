# el71v45_set_L2F50333T_instead_JBT6K71_by_default.vkp

One of the three initial patches (credits in the file: Azq2, Marie). Part of `SE89_initial.bin`.
It goes with `el71v45_no_gpio_hwid_read.vkp`.

| address | old | new | what |
|---|---|---|---|
| A060BFD0 | `strb r2,[r7]` | `strb r4,[r7]` | display type stored at A8EA921C |

**Why:** EL71 has a JBT6K71 240x320 display; S68 has an L2F50333T 132x176 one. With the id no
longer read from the GPIO pins, EL71 picks its own display driver, and the S68 shows only the
backlight on a black screen. Storing r4 instead of r2 selects the L2F50333T driver.
