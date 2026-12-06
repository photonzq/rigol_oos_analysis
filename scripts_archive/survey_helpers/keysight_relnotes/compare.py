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

HDR = "Infiniium UXR/MXR/EXR-Series Oscilloscope Software Release Notes"


def printed_numbers(d):
    out = []
    for i in range(d.page_count):
        lines = [l.strip() for l in d[i].get_text().splitlines() if l.strip()]
        num = None
        for j, l in enumerate(lines[:6]):
            if l.startswith("Infiniium") and "Release Notes" in l and j + 1 < len(lines):
                if re.fullmatch(r"\d+", lines[j + 1]):
                    num = lines[j + 1]
        # footer style fallback
        if num is None:
            for l in lines[-4:]:
                if re.fullmatch(r"\d+", l):
                    num = l
        out.append(num)
    return out


def sections(d):
    """Split the whole document text into version sections keyed by version string."""
    full = []
    for i in range(d.page_count):
        for l in d[i].get_text().splitlines():
            s = l.strip()
            if not s:
                continue
            if s.startswith("Infiniium UXR/MXR/EXR-Series Oscilloscope Software Release Notes"):
                continue
            full.append((i + 1, s))
    secs = {}
    order = []
    cur = "_front"
    secs[cur] = []
    order.append(cur)
    for pg, s in full:
        m = re.match(r"^Version\s+(\d+\.\d+\.\d+)", s)
        if m:
            cur = m.group(1)
            if cur in secs:
                cur = cur + "_dup"
            secs[cur] = []
            order.append(cur)
        secs[cur].append((pg, s))
    return secs, order


docs = {k: pymupdf.open(SRC + "\\" + v) for k, v in FILES.items()}
for k, d in docs.items():
    pn = printed_numbers(d)
    mism = [(i + 1, p) for i, p in enumerate(pn) if p != str(i + 1)]
    print(k, "printed-number mismatches (index1, printed):", mism)

secs = {k: sections(d) for k, d in docs.items()}
master_secs, master_order = secs["1151"]
print()
print("Sections in 1151:", master_order)
for k in ["1115", "1130", "1140"]:
    s, order = secs[k]
    print("=" * 70)
    print("Compare", k, "against 1151")
    for v in order:
        if v == "_front":
            continue
        if v not in master_secs:
            print("  ", v, "NOT IN 1151")
            continue
        a = [x[1] for x in s[v]]
        b = [x[1] for x in master_secs[v]]
        # normalise whitespace
        ja = re.sub(r"\s+", " ", " ".join(a))
        jb = re.sub(r"\s+", " ", " ".join(b))
        if ja == jb:
            continue
        sm = difflib.SequenceMatcher(None, ja, jb, autojunk=False)
        print("  ", v, "DIFFERS ratio=%.4f" % sm.ratio(), "pages here", sorted(set(x[0] for x in s[v])), "pages in 1151", sorted(set(x[0] for x in master_secs[v])))
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag != "equal":
                print("      %s | here: %r | 1151: %r" % (tag, ja[max(0, i1 - 40):i2 + 40][:300], jb[max(0, j1 - 40):j2 + 40][:300]))
