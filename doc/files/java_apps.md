# Preinstalled Java apps: set the phone's date to 2007

The EL71 Java apps in My stuff > Games (Brick Challenge, NY Nights) and My stuff > Applications
(Blog2Go, Download Assistant, Mobipocket Reader, PhotoEditor) are signed with the
"Siemens_mobile / Manufacturer Application Services" certificate, valid from 2004-02-20 to
2014-02-20. SE89 ships them unchanged. The phone checks the certificate when it installs an app,
which it does the first time the app is started. With a current date it refuses: "Installation
failed. Certificate expired!". (The S68 v52 apps were re-signed with a certificate valid until 2028,
so S68 starts its own preinstalled apps at any date.)

**What to do:** before starting a preinstalled app for the first time, set the phone's date to a
day in 2007 (Settings > Clock > Time/date > Change, type the year, Save). Start each app once, then
set the date back. An app installed this way keeps working at the current date, also after the
phone is switched off and on; only apps that were never started under 2007 are refused.

To test in an emulator:
- the web emulator (pmb887x-emu-web): Advanced > Date and time > "Year 2007" (or Custom) sets the
  date the phone starts at;
- pmb887x-emu: QEMU's `-rtc base=2007-12-05T12:00:00`, e.g.
  `python3 tools/emu.py start NAME build/SE89.bin -- -rtc base=2007-12-05T12:00:00`.

Results in pmb887x-emu (siemens-s68), build of 2026-12-05, started with the date 2007-12-05:

| app | result |
|---|---|
| Brick Challenge, NY Nights | start (240x320 games, cut to 132x176 as on S68) |
| Blog2Go | starts |
| Download Assistant | starts (its screens are 240x320, cut to 132x176) |
| Mobipocket Reader | starts |
| PhotoEditor | starts, Edit picture opens the picture browser |

No app asks a question while installing or starting: as trusted apps they do not get the prompts the
unsigned copies had ("Allow untrusted application to modify file system?" in Mobipocket Reader and
PhotoEditor, "Reduced functionality (missing interface) Install?" in PhotoEditor). Download
Assistant, which could not run unsigned because its manifest requires
`com.siemens.mp.drm.Content.read` ("Missing Java interface!"), now runs.

After the date was set back to 2026 (in Settings, and in a second run that booted the saved flash at
the current date) Brick Challenge, installed under 2007, still started; NY Nights, never started
under 2007, said "Installation failed. Certificate expired!".

## Deprecated: unsigned .jad files

Until 2026-12-05 SE89 shipped copies of five jads without the signature lines
(`MIDlet-Certificate-1-1`, `MIDlet-Certificate-1-2`, `MIDlet-Jar-RSA-SHA1`) in
`ffs/Data/Games` and `ffs/Data/Applications`, made by `tools/gen_unsigned_jads.py`, so the apps
installed as untrusted MIDlets at any date. They are no longer shipped and the script is no longer
run; it is kept for reference.
