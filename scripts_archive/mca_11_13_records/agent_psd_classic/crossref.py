"""Query the public Crossref API (no email, no personal data) to verify citations.

Usage: python -P crossref.py "<bibliographic query>" [rows]
       python -P crossref.py --doi <doi>
"""
import sys
import json
import time
import urllib.parse
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
UA = "psd-lit-survey/0.1"


def get(url):
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            print(f"  (attempt {attempt+1} failed: {e})")
            time.sleep(3 + 3 * attempt)
    return None


def show(it):
    au = ", ".join((a.get("given", "") + " " + a.get("family", "")).strip() for a in it.get("author", []))
    print(f"{it.get('DOI')} | {it.get('title')} | {au} | {it.get('container-title')} "
          f"vol {it.get('volume')} pp {it.get('page')} issued {it.get('issued', {}).get('date-parts')}")


def main():
    if sys.argv[1] == "--doi":
        d = get("https://api.crossref.org/works/" + urllib.parse.quote(sys.argv[2]))
        if d:
            show(d["message"])
        return
    rows = sys.argv[2] if len(sys.argv) > 2 else "3"
    q = urllib.parse.urlencode({"query.bibliographic": sys.argv[1], "rows": rows,
                                "select": "DOI,title,author,container-title,volume,page,issued"})
    d = get("https://api.crossref.org/works?" + q)
    if d:
        for it in d["message"]["items"]:
            show(it)


if __name__ == "__main__":
    main()
