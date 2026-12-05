# 60_model_s68.vkp: the flash says "S68", so emulators pick the S68 board

| address | old | new | what |
|---|---|---|---|
| A008FC70 | `"EL71"`, 0-padded to 16 bytes | `"S68"`, 0-padded to 16 bytes | model field of the flash info block |

**What:** The flash info block at A008FC00..A008FD3F holds the build dates, a variant byte at
A008FC50 (`E`, S68 `R`), the language group `lg1` at A008FC60, the model at A008FC70, the vendor
`SIEMENS` at A008FC80, a version string at A008FC90 and a pointer table at A008FD00 (A008FD04 is
the Get_Phone_Info table). The patch writes S68's 16-byte model field over EL71's.

**Why:** The emulators pick the board from this record when no device is given.
`SiemensFW::probeFullflash` (pmb887x-emu `src/siemens/fullflash.cpp`) is used both by the native
emulator without `--device` and by the web emulator's page (`site/features/fullflashes.js`
`detectDevice`, through the siemensfw wasm). It reads the vendor at 0x8FC80 (then 0x220, 0x880,
0xC80) and the model in the 16 bytes before it. It then uses the board "siemens-" + the model in
lower case. With `EL71` the page chose siemens-el71 for SE89, a 240x320 board, while SE89 runs on
S68 hardware. The emulator's ESN/OTP recovery (`getFullflashInfo`) reads the same record but only
needs a non-empty model.

**What the firmware does with it:** nothing found.
- No code addresses A008FC70 or A008FC80. The block is used only through its start: a BFC service
  handler (A04E72B4) returns the address A008FC00 to the PC tool, A04E7BE4 and A04E7BD0 return
  the dates at A008FC00 and A008FC08, and A04E7BB8 reads the byte at A008FC50.
- memwatch with `loads=on` over A008FC60..A008FC9F logged no reads during boot, *#06# (all four
  tabs), the browser (Internet menu and a page) and a Java game.
- So PC service tools that read the info block over BFC see "S68" after the patch. The phone's UI
  and network identity do not change.

**Not changed:**
- The firmware's own model is the build table at A0081084 (`45`, `SIEMENS`, `EL71`), read through
  Get_Phone_Info (A04E7ABC; index 7 version, 8 vendor, 9 model). It feeds *#06# "About phone"
  (`Product: EL71`), the SW INFO text (A09E20C2), the Java `microedition.platform` `SIE-EL71/45`
  (A0A0F6CC), and the browser user agent `SIE-EL71/45 UP.Browser/...` (A06C7692; a `user-agent` PD
  entry overrides it). Changing it would change those, and the emulators do not need it.
- The boot record at A003E000 (`EL71`, vendor `SIEMENS` at A003E010) is written by A0002930 and
  returned by the boot-mode identification (A00160A8, case 6). The probe does not read it, because
  it finds the record at 0x8FC80 first. No load of it was traced either.

**Check:** in `/workspace/pmb887x-emu-web`, `node tools/checks/detect-check.mjs` and
`tools/checks/detect-web.mjs` (Playwright, page served by `tools/dev/serve.mjs`) detect
`build/SE89.bin` as `S68 → siemens-s68`, and the same build without this patch as
`EL71 → siemens-el71`. The scripts take the expected board from the file's real name, so the files
were linked as `SE89_S68.bin` and `SE89_EL71.bin`. The native emulator without `--device` logs
`Detected device: siemens-s68 (SIEMENS S68)`.
