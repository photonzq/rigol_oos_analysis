import re, sys, os, urllib.request

ids = """54893487473 54893511529 54893511499 54893489138 54893558315 54893513279 54892381007
54893557790 54893262841 54892380942 54893488243 54893262416 54893262406 54893512244 54892380307
54892380232 54893511864 54893511839 54893487833 54892379737 54893556475 54893261576 54892379847""".split()

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0"}

def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()

for n, pid in enumerate(ids, 1):
    html = get(f"https://www.flickr.com/photos/eevblog/{pid}/in/album-72177720330041928").decode("utf-8", "replace")
    names = set(re.findall(pid + r"_[0-9a-f]+_(?:o|4k|k)\.jpg", html))
    pick = None
    for suf in ("_4k.jpg", "_o.jpg", "_k.jpg"):
        for nm in names:
            if nm.endswith(suf):
                pick = nm
                break
        if pick:
            break
    if not pick:
        print(n, pid, "no large size found")
        continue
    m = re.search(r"live\.staticflickr\.com/(\d+)/" + re.escape(pick), html)
    server = m.group(1) if m else "65535"
    url = f"https://live.staticflickr.com/{server}/{pick}"
    data = get(url)
    fn = os.path.join(out, f"{n:02d}_{pid}.jpg")
    with open(fn, "wb") as f:
        f.write(data)
    print(n, pid, pick, len(data))
