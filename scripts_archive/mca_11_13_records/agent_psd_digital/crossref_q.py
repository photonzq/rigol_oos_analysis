import sys, json, urllib.request, urllib.parse
UA = {"User-Agent": "literature-lookup/1.0"}
for q in sys.argv[1:]:
    url = "https://api.crossref.org/works?" + urllib.parse.urlencode({"query.bibliographic": q, "rows": 2, "select": "DOI,title,container-title,volume,page,issued,author"})
    try:
        d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40))
    except Exception as e:
        print("ERR", q, e); continue
    print("=====", q)
    for it in d["message"]["items"]:
        au = ", ".join((a.get("family") or "") for a in (it.get("author") or [])[:4])
        print(" -", (it.get("title") or [""])[0], "|", au, "|", (it.get("container-title") or [""])[0], it.get("volume"), it.get("page"), (it.get("issued") or {}).get("date-parts"), "|", it.get("DOI"))
