"""Fetch bibliographic data and reconstructed abstracts from the public OpenAlex API.

No API key, no email or other personal data is sent.
Usage: python -P openalex_abs.py <doi> [<doi> ...]
"""
import sys
import json
import time
import urllib.parse
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
UA = "psd-lit-survey/0.1"


def get(url):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            print(f"  (attempt {attempt+1} failed: {e})")
            time.sleep(3 + 3 * attempt)
    return None


def rebuild(inv):
    if not inv:
        return None
    pos = []
    for word, idxs in inv.items():
        for i in idxs:
            pos.append((i, word))
    pos.sort()
    return " ".join(w for _, w in pos)


def main():
    for doi in sys.argv[1:]:
        url = "https://api.openalex.org/works/doi:" + urllib.parse.quote(doi, safe="/:()")
        d = get(url)
        print("=====", doi)
        if not d:
            continue
        auth = ", ".join(a.get("author", {}).get("display_name", "") for a in d.get("authorships", []))
        src = (d.get("primary_location") or {}).get("source") or {}
        bib = d.get("biblio", {})
        print("title:", d.get("title"))
        print("authors:", auth)
        print("venue:", src.get("display_name"), "| vol", bib.get("volume"), "| pp", bib.get("first_page"), "-", bib.get("last_page"), "| year", d.get("publication_year"))
        oa = d.get("open_access", {})
        print("open access:", oa.get("is_oa"), oa.get("oa_url"))
        print("abstract:", rebuild(d.get("abstract_inverted_index")))
        time.sleep(1)


if __name__ == "__main__":
    main()
