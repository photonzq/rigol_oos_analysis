import sys, json, urllib.request, urllib.parse
UA = {"User-Agent": "Mozilla/5.0 (literature lookup)", "Accept": "application/json"}
for t in sys.argv[1:]:
    url = "https://www.osti.gov/api/v1/records?" + urllib.parse.urlencode({"title": t, "rows": 5})
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40)
        d = json.load(r)
    except Exception as e:
        print("ERR", t, e); continue
    print("=====", t)
    for w in d[:5]:
        links = [l.get("href") for l in w.get("links", []) if l.get("rel") in ("fulltext", "citation")]
        print(" -", w.get("title"), "|", w.get("journal_name"), w.get("publication_date"), "| osti_id", w.get("osti_id"), "| doi", w.get("doi"), "|", links)
