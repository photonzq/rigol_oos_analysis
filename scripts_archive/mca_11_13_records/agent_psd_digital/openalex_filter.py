import sys, json, urllib.request, urllib.parse
UA = {"User-Agent": "Mozilla/5.0 (literature lookup)"}
# usage: openalex_filter.py "title.search:..." ...
for f in sys.argv[1:]:
    url = "https://api.openalex.org/works?" + urllib.parse.urlencode({"filter": f, "per-page": 5, "select": "doi,display_name,publication_year,biblio,primary_location,authorships"})
    try:
        d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40))
    except Exception as e:
        print("ERR", f, e); continue
    print("=====", f)
    for w in d.get("results", []):
        b = w.get("biblio") or {}; src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name")
        au = ", ".join(a["author"]["display_name"] for a in (w.get("authorships") or [])[:4])
        print(" -", w.get("display_name"), "|", au, "|", src, w.get("publication_year"), b.get("volume"), b.get("first_page"), b.get("last_page"), "|", w.get("doi"))
