import json, sys
d = json.load(open(sys.argv[1], encoding='utf-8'))
for p in d:
    for o in p.get('opns', []):
        print(f"{p['ispnName']:14s} {o['opnName']:22s} {o.get('packageNameOpn')!s:10s} status={o.get('productStatusInfo')!s:14s} eol={str(o.get('eolIssuedDate'))[:10]} mass={str(o.get('massMarketDate'))[:10]}")
