"""Extract the text of one SMF forum post (by message id) from a saved EEVblog page.
Usage: python -I posttext.py <page.html> <msgid> [<msgid> ...]"""
import html, re, sys
sys.stdout.reconfigure(encoding="utf-8")
s = open(sys.argv[1], encoding="utf-8", errors="replace").read()
for mid in sys.argv[2:]:
    i = s.find(f'id="msg_{mid}"')
    if i < 0:
        print(f"== msg{mid}: not on this page"); continue
    # header info before the post body
    hstart = s.rfind('<div class="keyinfo"', 0, i)
    hdr = s[hstart:i] if hstart >= 0 else ""
    j = s.find('<div class="moderatorbar"', i)
    body = s[i:j if j > 0 else i + 20000]
    def txt(x):
        x = re.sub(r"(?s)<script.*?</script>", "", x)
        x = re.sub(r"<br\s*/?>", "\n", x)
        x = re.sub(r"</(div|p|li|blockquote)>", "\n", x)
        x = re.sub(r"<[^>]+>", "", x)
        return re.sub(r"\n\s*\n+", "\n", html.unescape(x)).strip()
    print(f"== msg{mid}\n[{txt(hdr)[:300]}]\n{txt(body)}\n")
