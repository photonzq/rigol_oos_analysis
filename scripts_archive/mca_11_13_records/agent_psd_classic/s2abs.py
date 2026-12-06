"""Fetch title/abstract/open-access info for DOIs from the public Semantic Scholar Graph API (no key, no personal data).

Usage: python -P s2abs.py <doi> [<doi> ...]
"""
import sys
import json
import time
import urllib.parse
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
UA = "psd-lit-survey/0.1"
FIELDS = "title,year,venue,abstract,openAccessPdf,externalIds,citationCount"


def get(url):
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            print(f"  (attempt {attempt+1} failed: {e})")
            time.sleep(5 + 5 * attempt)
    return None


def main():
    for doi in sys.argv[1:]:
        url = "https://api.semanticscholar.org/graph/v1/paper/DOI:" + urllib.parse.quote(doi) + "?fields=" + FIELDS
        d = get(url)
        print("=====", doi)
        if d:
            print("title:", d.get("title"), "| year:", d.get("year"), "| venue:", d.get("venue"))
            print("openAccessPdf:", d.get("openAccessPdf"))
            print("abstract:", d.get("abstract"))
        time.sleep(2)


if __name__ == "__main__":
    main()
