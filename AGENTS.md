# Ground rules

- Every patch is a `.vkp` in `patches/`, same style as the existing ones (EL71v45 header,
  cp1251, flash-relative offsets, old/new bytes so it can be verified and undone).
- New patches apply on top of `SE89_initial.bin`, in order, and are numbered (`01_...`, `02_...`).
- Nothing in the phone's filesystem (FFS) is patched: a file's place in the flash moves whenever the
  filesystem is written. Such files are delivered as files in `ffs/`, laid out by drive
  (`ffs/Config/...` goes to `2:\...` on the phone), with instructions in `doc/files/`.
  `tools/build.py` copies them into the built flash for the emulator (`tools/ffs.mjs`, node-sie-ffs),
  after deleting the files `ffs/delete.txt` lists.
- Fullflash binaries and the Ghidra export are not committed (see `.gitignore`); builds are
  regenerated from the patches.
- Testing is done in pmb887x-emu only: `--device=siemens-s68` with the built fullflash.
  A patch is accepted only once its screenshots look right and the phone still boots and navigates.
