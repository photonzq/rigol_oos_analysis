import re
import difflib
import pymupdf

SRC = r"<notes folder>\sources\datasheets\keysight_mxr_rtsa"
FILES = {
    "1115": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-15-00101.pdf",
    "1130": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-30-00406.pdf",
    "1140": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-40-00105.pdf",
    "1151": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-51-00102.pdf",
}
OLDHDR = "Infiniium UXR/MXR/EXR-Series Oscilloscope Software Release Notes"
NEWHDR = "Keysight UXR/MXR/EXR-Series Real-Time Oscilloscopes Software Release Notes"
BULLETS = "\uf0a7\u25aa\u2022\uf0b7\u25cf\u25a0"


def page_lines(page):
    lines = [l.strip() for l in page.get_text().splitlines()]
    lines = [l for l in lines if l]
    out = []
    printed = None
    skip_next_digit = False
    for l in lines:
        if l.startswith(OLDHDR):
            skip_next_digit = True
            continue
        if skip_next_digit and re.fullmatch(r"\d+", l):
            printed = l
            skip_next_digit = False
            continue
        skip_next_digit = False
        if l == NEWHDR:
            continue
        m = re.fullmatch(r"(\d+)\s*/\s*(\d+)", l)
        if m:
            printed = l
            continue
        out.append(l)
    return out, printed


def norm(s):
    for b in BULLETS:
        s = s.replace(b, " * ")
    s = s.replace("\u201c", '"').replace("\u201d", '"').replace("\u2019", "'").replace("\u2018", "'")
    s = s.replace("\u2013", "-").replace("\u2014", "-")
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def sections(d):
    secs = {}
    order = []
    cur = "_front"
    secs[cur] = []
    order.append(cur)
    for i in range(d.page_count):
        lines, _ = page_lines(d[i])
        for s in lines:
            m = re.match(r"^Version\s+(\d+\.\d+\.\d+)", s)
            if m:
                cur = m.group(1)
                if cur in secs:
                    cur = cur + "_dup"
                secs[cur] = []
                order.append(cur)
            secs[cur].append((i + 1, s))
    return secs, order


docs = {k: pymupdf.open(SRC + "\\" + v) for k, v in FILES.items()}
for k, d in docs.items():
    pr = []
    for i in range(d.page_count):
        _, p = page_lines(d[i])
        pr.append("%d:%s" % (i + 1, p))
    print(k, " ".join(pr))

secs = {k: sections(d) for k, d in docs.items()}
master, morder = secs["1151"]
for k in ["1115", "1130", "1140"]:
    s, order = secs[k]
    print("=" * 70)
    print("Compare", k, "against 1151; sections only in", k, ":", [v for v in order if v not in master and v != "_front"])
    for v in order:
        if v == "_front" or v not in master:
            continue
        ja = norm(" ".join(x[1] for x in s[v]))
        jb = norm(" ".join(x[1] for x in master[v]))
        if ja == jb:
            continue
        sm = difflib.SequenceMatcher(None, ja, jb, autojunk=False)
        print("  ", v, "DIFFERS ratio=%.4f" % sm.ratio(), "pages here", sorted(set(x[0] for x in s[v])), "pages in 1151", sorted(set(x[0] for x in master[v])))
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag != "equal":
                print("      %s | here: %r | 1151: %r" % (tag, ja[max(0, i1 - 50):i2 + 50][:400], jb[max(0, j1 - 50):j2 + 50][:400]))
print("Front matter of 1151:", norm(" ".join(x[1] for x in master["_front"]))[:3000])
