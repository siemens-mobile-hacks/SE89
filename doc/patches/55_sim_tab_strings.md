# 55_sim_tab_strings.vkp: "<Own numbers>" and "<Protected SIM>"

| address | what |
|---|---|
| 15BFE00..15BFE54 | copy of language block 1149 with `<Own numbers>` in place of `<Ownnumbers>` |
| 15BFE58..15BFECF | copy of language block 285 with `<Protected SIM>` in place of `<ProtectedSIM>` |
| 15FCEE4 | block 1149 pointer A15E9C26 -> A15BFE00 |
| 15FC164 | block 285 pointer A15C8355 -> A15BFE58 |

**What:** the language pack (A15C0000) keeps its strings in blocks of eight NUL-terminated strings,
each block starting with 0xFF; the table at A15FBCF0 holds one absolute pointer per block. A longer
string does not fit in place, so the two blocks are copied to free (0xFF) space before the pack, with
the space added, and their pointers are moved to the copies. The other strings of the blocks are
unchanged.

**Why:** the SIM tab of Contacts showed `<Ownnumbers>` and `<ProtectedSIM>`, EL71's shortened
strings for its layout. S68 and S75 show `<Own numbers>` and `<Protected SIM>`, and they fit on the
132 px screen.

The copies use 15BFE00..15BFECF, the end of the free area 12FA094..15BFFFF (see
[free_space](../free_space.md)); another patch that puts data there must use other addresses.
