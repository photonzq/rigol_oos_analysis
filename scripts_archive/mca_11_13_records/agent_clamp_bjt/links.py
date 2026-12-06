import re, sys
# usage: links.py <html> <keyword regex>  -> prints URLs found within +-400 chars of each keyword hit
t = open(sys.argv[1], encoding='utf-8', errors='ignore').read()
t = t.replace('\\u002F', '/').replace('\\/', '/')
kw = re.compile(sys.argv[2], re.I)
url = re.compile(r'https?://[^"\'\s<>\\]+')
seen = set()
for m in kw.finditer(t):
    s = t[max(0, m.start() - 400):m.end() + 400]
    for u in url.findall(s):
        if u not in seen:
            seen.add(u)
            print(m.group(0), '|', u)
