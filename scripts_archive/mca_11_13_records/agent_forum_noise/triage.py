"""Print short snippets around noise-term matches for each post (own text), for triage.
Usage: python -I triage.py <in.json> <out.txt> <regex>
"""
import sys, json, re
inp, out, pat = sys.argv[1], sys.argv[2], sys.argv[3]
rx = re.compile(pat, re.I)
posts = json.load(open(inp, encoding='utf-8'))
def sq(t):
    return re.sub(r'\[QUOTE>>.*?<<QUOTE\]', ' [q] ', t, flags=re.S)
with open(out, 'w', encoding='utf-8') as f:
    for r in posts:
        own = sq(r['text']).replace('\n', ' ')
        ms = list(rx.finditer(own))
        if not ms:
            continue
        snips = []
        last = -1000
        for m in ms:
            if m.start() - last < 150:
                continue
            a, b = max(0, m.start() - 120), min(len(own), m.end() + 140)
            snips.append(own[a:b])
            last = m.start()
            if len(snips) >= 3:
                break
        natt = len([i for i in r['images'] if i.startswith('ATT: ') and not i.endswith('| ')])
        f.write('#%s msg%s %s %s [att %d]: %s\n' % (r['reply_no'], r['msg_id'], r['author'], r['date'][:18], natt, ' ... '.join(snips)))
print('ok')
