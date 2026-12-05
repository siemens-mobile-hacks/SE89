# 50_java_list_date.vkp: date only under Java names

| address | old | new | what |
|---|---|---|---|
| A072C1B4 | `mov r1,#0x20` | `b 0xA072C098` | return after the date, before the space and the time are appended |

**What:** My stuff > Games and Applications list Java applications with the name on the first line
and the install date on the second. EL71 builds that second line in A072BF88 (item types 0x20 and
0x40): the date (A08D9EF6), a space, then the time (A08D9D78). The patch leaves the function right
after the date is appended, so the line is only the date.

**Why:** On the 132 px screen the date and time ("05-08-01 03:53") did not fit and were cut at the
right. S68 and S75 show only the date in this list. Long names are still cut at the right edge, as
on S68 and S75.
