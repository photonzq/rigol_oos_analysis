"""Parse saved SMF 2.0 forum pages (EEVblog) into a JSON list of posts.

Usage: python -I smf_parse.py <out.json> <page1.html> [<page2.html> ...]

Each post record: msg_id, reply_no, author, date, subject, text, images
(attachment and inline image URLs), page_file.
"""
import sys, json, re
from bs4 import BeautifulSoup


def parse_page(path):
    with open(path, 'rb') as f:
        raw = f.read()
    soup = BeautifulSoup(raw, 'html.parser')
    posts = []
    for wrap in soup.select('div.post_wrapper'):
        rec = {'page_file': path}
        a = wrap.select_one('div.poster h4 a') or wrap.select_one('div.poster h4')
        rec['author'] = a.get_text(strip=True) if a else ''
        kh = wrap.select_one('div.keyinfo h5')
        rec['subject'] = kh.get_text(strip=True) if kh else ''
        st = wrap.select_one('div.keyinfo div.smalltext')
        st_text = st.get_text(' ', strip=True) if st else ''
        m = re.search(r'Reply\s*#\s*(\d+)', st_text)
        rec['reply_no'] = int(m.group(1)) if m else 0
        # date: strip the "Reply #N on:" prefix and the guillemets
        d = re.sub(r'^.*?on:\s*', '', st_text)
        d = d.replace('«', '').replace('»', '').strip()
        rec['date'] = d
        inner = wrap.select_one('div.inner')
        mid = ''
        if inner is not None and inner.get('id', '').startswith('msg_'):
            mid = inner['id'][4:]
        rec['msg_id'] = mid
        # body text, keeping quote blocks marked
        text = ''
        imgs = []
        if inner is not None:
            for q in inner.select('div.quoteheader'):
                q.insert_before('[QUOTE-HEADER] ')
            for q in inner.select('blockquote'):
                q.insert_before(' [QUOTE>> ')
                q.insert_after(' <<QUOTE] ')
            for im in inner.select('img'):
                src = im.get('src', '')
                if src:
                    imgs.append(src)
            for lk in inner.select('a'):
                href = lk.get('href', '')
                if href and ('youtu' in href or 'imgur' in href or '.pdf' in href.lower()):
                    imgs.append('LINK: ' + href)
            text = inner.get_text('\n', strip=True)
        # attachments block
        att = wrap.select('div.attachments a')
        for lk in att:
            href = lk.get('href', '')
            name = lk.get_text(' ', strip=True)
            if href:
                imgs.append('ATT: ' + href + ' | ' + name)
        for im in wrap.select('div.attachments img'):
            src = im.get('src', '')
            if src:
                imgs.append('ATTIMG: ' + src)
        rec['text'] = text
        rec['images'] = sorted(set(imgs))
        posts.append(rec)
    return posts


def main():
    out = sys.argv[1]
    allposts = []
    for p in sys.argv[2:]:
        allposts.extend(parse_page(p))
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(allposts, f, ensure_ascii=False, indent=1)
    print(len(allposts), 'posts parsed into', out)


if __name__ == '__main__':
    main()
