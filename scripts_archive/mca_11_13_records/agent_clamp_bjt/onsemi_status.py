import re, sys
t = open(sys.argv[1], encoding='utf-8', errors='ignore').read()
want = set(sys.argv[2].split(','))
for m in re.finditer(r'"@type":"Product","name":"([^"]+)","sku":"[^"]*","mpn":"[^"]*","additionalProperty":\[\{"@type":"PropertyValue","name":"Status","value":"([^"]+)"', t):
    name, st = m.group(1), m.group(2)
    if any(name.startswith(w) for w in want):
        print(name, '|', st)
