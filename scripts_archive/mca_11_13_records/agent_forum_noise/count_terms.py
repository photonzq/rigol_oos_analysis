"""Count posts (own text, quotes removed) matching each of several regexes.

Usage: python -I count_terms.py <in.json> [<in.json> ...]
"""
import sys, json, re

PATS = {
    'noise': r'nois',
    'nV': r'\bnV\b|nanovolt',
    'perHz': r'(rt|sqrt|√|root)\s*\(?\s*hz|/\s*hz\b|hz\^?-?1/2|per\s+root',
    'one_over_f': r'1/f|flicker|pink noise',
    'corner': r'corner',
    'PSD': r'\bpsd\b|spectral density|noise density|dbm/hz|dbv/|dbfs',
    'rms_uv': r'(u|µ|μ)v\s*(rms|ac)|ac\.?\s*rms|stdev|std\.?\s*dev',
    'fft_noise': r'fft.{0,80}nois|nois.{0,80}fft',
}

def strip_quotes(t):
    return re.sub(r'\[QUOTE>>.*?<<QUOTE\]', ' ', t, flags=re.S)

for fn in sys.argv[1:]:
    posts = json.load(open(fn, encoding='utf-8'))
    print(fn, len(posts))
    for k, p in PATS.items():
        rx = re.compile(p, re.I)
        n = sum(1 for r in posts if rx.search(strip_quotes(r['text'])))
        print('   %-12s %d' % (k, n))
