"""List noise-related posts by given authors across all parsed thread JSON files.
Usage: python -I by_author.py <author1,author2,...>
"""
import json, glob, re, os, sys
authors = set(sys.argv[1].split(','))
for f in sorted(glob.glob('downloads/*.json')):
    p = json.load(open(f, encoding='utf-8'))
    for r in p:
        if r['author'] in authors:
            own = re.sub(r'\[QUOTE>>.*?<<QUOTE\]', ' ', r['text'], flags=re.S)
            if re.search(r'nois|nV|spectr|density', own, re.I):
                line = '%s | #%s msg%s %s %s | %s' % (os.path.basename(f)[:30], r['reply_no'], r['msg_id'], r['author'], r['date'][:20], own[:160].replace('\n', ' '))
                print(line.encode('ascii', 'replace').decode())
