#!/usr/bin/env bash
# Download one URL into its own new subfolder of screen_diodes.
# Usage: dl.sh <label> <url> [filename]
SD="<work dir>/screen_diodes"
label="$1"; url="$2"; fname="${3:-$(basename "${url%%\?*}")}"
dir="$SD/dl_${label}"
if [ -e "$dir" ]; then echo "EXISTS: $dir"; exit 1; fi
mkdir -p "$dir"
curl -sS -L --max-time 120 -A "Mozilla/5.0 (Windows NT 10.0; Win64; x64)" -o "$dir/$fname" "$url"
rc=$?
sz=$(stat -c %s "$dir/$fname" 2>/dev/null)
ty=$(file -b "$dir/$fname" 2>/dev/null | cut -c1-60)
echo "rc=$rc size=$sz type=$ty -> $dir/$fname"
