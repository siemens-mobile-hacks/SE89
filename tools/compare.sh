#!/bin/sh
# compare.sh <out.png> <set-dir>...   one row per screenshot set (same file names), labelled with the dir name
set -e
out=$1; shift
tmp=$(mktemp -d "$(dirname "$0")/../tmp/compare.XXXXXX")
i=0
for d in "$@"; do
	i=$((i + 1))
	montage "$d"/*.png -tile x1 -geometry 132x176+2+2 -background '#202020' "$tmp/row$i.png"
	convert "$tmp/row$i.png" -gravity north -background '#202020' -fill white -splice 0x14 \
		-pointsize 11 -annotate +0+1 "$(basename "$d")" "$tmp/row$i.png"
done
convert "$tmp"/row*.png -append "$out"
rm -r "$tmp"
