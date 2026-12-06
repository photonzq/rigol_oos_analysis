"""Download EEVblog attachments by id.

Usage: python -I get_atts.py <board> <slug> <outdir> <prefix> <attach_id> [<attach_id> ...]
Saves <outdir>/<prefix>_<attach_id>.<ext> (extension from content type).
"""
import sys, os, time, urllib.request

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/120.0 Safari/537.36')
board, slug, outdir, prefix = sys.argv[1:5]
os.makedirs(outdir, exist_ok=True)
for aid in sys.argv[5:]:
    url = 'https://www.eevblog.com/forum/%s/%s/?action=dlattach;attach=%s;image' % (board, slug, aid)
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            ct = r.headers.get('Content-Type', '')
            data = r.read()
    except Exception as e:
        print('FAIL', aid, e)
        continue
    ext = 'png' if 'png' in ct else ('jpg' if 'jpeg' in ct else ('gif' if 'gif' in ct else 'bin'))
    if data[:4] == b'\x89PNG':
        ext = 'png'
    elif data[:3] == b'\xff\xd8\xff':
        ext = 'jpg'
    fn = os.path.join(outdir, '%s_%s.%s' % (prefix, aid, ext))
    with open(fn, 'wb') as f:
        f.write(data)
    print(fn, len(data), ct)
    time.sleep(1.0)
