"""Download all pages of an EEVblog (SMF) thread politely.

Usage: python -I smf_download.py <board> <slug> <outdir> [delay_s]
Example: python -I smf_download.py testgear show-us-your-noise-floor downloads/show_noise 1.5
Pages are saved as p00000.html, p00025.html, ... (offset in name).
"""
import sys, os, re, time, urllib.request

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/120.0 Safari/537.36')


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def main():
    board, slug, outdir = sys.argv[1], sys.argv[2], sys.argv[3]
    delay = float(sys.argv[4]) if len(sys.argv) > 4 else 1.5
    os.makedirs(outdir, exist_ok=True)
    base = 'https://www.eevblog.com/forum/%s/%s/' % (board, slug)
    first = os.path.join(outdir, 'p00000.html')
    if not os.path.exists(first) or os.path.getsize(first) < 10000:
        data = get(base)
        with open(first, 'wb') as f:
            f.write(data)
        time.sleep(delay)
    with open(first, 'rb') as f:
        html = f.read().decode('utf-8', 'replace')
    offs = [int(m) for m in re.findall(re.escape(base) + r'(\d+)/', html)]
    maxoff = max(offs) if offs else 0
    print('max offset', maxoff, flush=True)
    for off in range(25, maxoff + 1, 25):
        fn = os.path.join(outdir, 'p%05d.html' % off)
        if os.path.exists(fn) and os.path.getsize(fn) > 10000:
            continue
        for attempt in range(3):
            try:
                data = get(base + '%d/' % off)
                with open(fn, 'wb') as f:
                    f.write(data)
                break
            except Exception as e:
                print('retry', off, e, flush=True)
                time.sleep(5)
        time.sleep(delay)
    print('done', slug, flush=True)


if __name__ == '__main__':
    main()
