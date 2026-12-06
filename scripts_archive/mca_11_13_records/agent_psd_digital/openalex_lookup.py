import sys, json, urllib.request, urllib.parse
# usage: openalex_lookup.py "title 1" "title 2" ...  -> prints top match metadata and OA locations (no personal data sent)
UA = {"User-Agent": "Mozilla/5.0 (literature lookup)"}
for t in sys.argv[1:]:
    q = urllib.parse.quote(t)
    url = f"https://api.openalex.org/works?search={q}&per-page=3&select=id,doi,display_name,publication_year,primary_location,open_access,best_oa_location,locations,biblio,authorships"
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40)
        d = json.load(r)
    except Exception as e:
        print("ERR", t, e); continue
    print("=====", t)
    for w in d.get("results", [])[:2]:
        src = (w.get("primary_location") or {}).get("source") or {}
        b = w.get("biblio") or {}
        auth = ", ".join(a["author"]["display_name"] for a in (w.get("authorships") or [])[:6])
        print(" -", w.get("display_name"))
        print("   ", auth)
        print("   ", src.get("display_name"), w.get("publication_year"), "vol", b.get("volume"), "pp", b.get("first_page"), "-", b.get("last_page"), "doi", w.get("doi"))
        oa = w.get("open_access") or {}
        print("    OA:", oa.get("is_oa"), oa.get("oa_status"), oa.get("oa_url"))
        for L in (w.get("locations") or []):
            if L.get("pdf_url") or (L.get("is_oa")):
                s = (L.get("source") or {}).get("display_name")
                print("    loc:", s, L.get("landing_page_url"), L.get("pdf_url"), L.get("version"))
