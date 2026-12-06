"""Dump a range of posts (by reply number) from a parsed thread JSON, with quotes kept.
Usage: python -I dump_range.py <in.json> <out.txt> <first_reply> <last_reply>
"""
import sys, json
inp, out, a, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
posts = json.load(open(inp, encoding='utf-8'))
with open(out, 'w', encoding='utf-8') as f:
    for r in posts:
        if a <= r['reply_no'] <= b:
            f.write('=' * 80 + '\n')
            f.write('#%s msg%s | %s | %s\n' % (r['reply_no'], r['msg_id'], r['author'], r['date']))
            f.write(r['text'] + '\n')
            atts = [i for i in r['images'] if i.startswith('ATT: ') and not i.endswith('| ')]
            if atts:
                f.write('ATTACHMENTS: ' + ' ; '.join(x[5:] for x in atts) + '\n')
            inl = [i for i in r['images'] if not i.startswith('ATT') and not i.startswith('data:') and 'Smileys' not in i]
            if inl:
                f.write('INLINE/LINKS: ' + ' ; '.join(inl) + '\n')
print('ok')
