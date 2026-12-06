import sys, json, urllib.request, time
UA = {"User-Agent": "Mozilla/5.0 (literature lookup)"}
for doi in sys.argv[1:]:
    url = f"https://api.semanticscholar.org/graph/v1/paper/DOI:{doi}?fields=title,year,venue,openAccessPdf,externalIds,isOpenAccess"
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40)
        d = json.load(r)
        print(doi, "|", d.get("title"), "|", d.get("year"), "|", d.get("isOpenAccess"), "|", (d.get("openAccessPdf") or {}).get("url"), "|", (d.get("externalIds") or {}).get("ArXiv"))
    except Exception as e:
        print(doi, "ERR", e)
    time.sleep(3.5)
