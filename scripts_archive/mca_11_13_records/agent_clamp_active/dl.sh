#!/usr/bin/env bash
# Download one file into its own new subfolder of screen_active.
# Usage: dl.sh <subfolder-name> <file-name> <url>
# Uses HTTP/1.1 and generic browser-like headers (some vendor CDNs stall otherwise).
# Run downloads from the same host one at a time; bursts get the connection reset.
base="<work dir>/screen_active"
name="$1"; fn="$2"; url="$3"
d="$base/dl_$name"
mkdir -p "$d"
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
code=$(curl --http1.1 --compressed -sSL --max-time 60 -A "$UA" \
  -H "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8" \
  -H "Accept-Language: en-US,en;q=0.9" -H "Accept-Encoding: gzip, deflate, br" -H "Upgrade-Insecure-Requests: 1" \
  -H "Sec-Fetch-Dest: document" -H "Sec-Fetch-Mode: navigate" -H "Sec-Fetch-Site: none" -H "Sec-Fetch-User: ?1" \
  -o "$d/$fn" -w "%{http_code} %{content_type} %{size_download}" "$url")
echo "$name: $code -> $(file -b "$d/$fn" 2>/dev/null | cut -c1-30)"
