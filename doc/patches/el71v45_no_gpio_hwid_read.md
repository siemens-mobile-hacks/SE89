# el71v45_no_gpio_hwid_read.vkp

One of the three initial patches (credits in the file: Azq2, Marie). Part of `SE89_initial.bin`.

| address | old | new | what |
|---|---|---|---|
| A0561240 | `mov r6,#0` | `mov r6,#8` | hardware id result |
| A0561244 | `add r0,r5,r5,lsl #1` | `bl 0xA0561298` | skip the code that reads the id from GPIO pins |

**Why:** EL71 computes a hardware id from the state of GPIO pins. The S68 board wires those pins
differently, so EL71 would detect the wrong hardware. The patch skips the GPIO code and uses a fixed
id ("skip all the code that computes the HWID from the GPIO pins and go straight on"). It is
unrelated to the "HWID Changer" and "HWID Remover" patches.
