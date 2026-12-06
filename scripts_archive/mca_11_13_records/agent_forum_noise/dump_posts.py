"""Dump parsed posts to a UTF-8 text file; optional keyword filter.

Usage: python -I dump_posts.py <in.json> <out.txt> [regex] [--noquote]
With a regex, only posts whose own text (quotes removed if --noquote) matches are written.
"""
import sys, json, re

inp, out = sys.argv[1], sys.argv[2]
pat = None
noquote = '--noquote' in sys.argv
args = [a for a in sys.argv[3:] if a != '--noquote']
if args:
    pat = re.compile(args[0], re.I)
posts = json.load(open(inp, encoding='utf-8'))


def strip_quotes(t):
    return re.sub(r'\[QUOTE>>.*?<<QUOTE\]', '[quote removed]', t, flags=re.S)


n = 0
with open(out, 'w', encoding='utf-8') as f:
    for r in posts:
        t = r['text']
        own = strip_quotes(t)
        if pat is not None and not pat.search(own if noquote else t):
            continue
        n += 1
        f.write('=' * 80 + '\n')
        f.write('#%s msg%s | %s | %s\n' % (r['reply_no'], r['msg_id'], r['author'], r['date']))
        f.write((own if noquote else t) + '\n')
        atts = [i for i in r['images'] if i.startswith('ATT: ') and not i.endswith('| ')]
        others = [i for i in r['images'] if not i.startswith('ATT') and not i.startswith('data:')]
        if atts:
            f.write('ATTACHMENTS: ' + ' ; '.join(a[5:] for a in atts) + '\n')
        if others:
            f.write('INLINE/LINKS: ' + ' ; '.join(others) + '\n')
print(n, 'posts written to', out)
