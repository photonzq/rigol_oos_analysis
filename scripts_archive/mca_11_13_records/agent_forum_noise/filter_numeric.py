"""Dump posts whose own text (quotes removed) mentions noise-like terms AND has a voltage/dB number.
Usage: python -I filter_numeric.py <in.json> <out.txt> <exclude_ids_comma_or_empty>
"""
import sys, json, re
inp, out = sys.argv[1], sys.argv[2]
excl = set(sys.argv[3].split(',')) if len(sys.argv) > 3 and sys.argv[3] else set()
posts = json.load(open(inp, encoding='utf-8'))
t1 = re.compile(r'nois|floor|rms|stdev|std\.? ?dev|1/f|flicker|density', re.I)
t2 = re.compile(r'\d[\d.,]*\s*(u|µ|μ|n|m)\s?v\b|\d[\d.,]*\s*(uv|µv|μv|nv)|-?\d+(\.\d+)?\s*db', re.I)
def sq(t):
    return re.sub(r'\[QUOTE>>.*?<<QUOTE\]', ' [q] ', t, flags=re.S)
n = 0
with open(out, 'w', encoding='utf-8') as f:
    for r in posts:
        if r['msg_id'] in excl:
            continue
        own = sq(r['text'])
        if t1.search(own) and t2.search(own):
            n += 1
            f.write('=' * 80 + '\n#%s msg%s | %s | %s\n%s\n' % (r['reply_no'], r['msg_id'], r['author'], r['date'], own))
            atts = [i[5:] for i in r['images'] if i.startswith('ATT: ') and not i.endswith('| ')]
            if atts:
                f.write('ATT: ' + ' ; '.join(a.split('attach=')[1] for a in atts) + '\n')
print(n)
