import re
import pymupdf

SRC = r"<notes folder>\sources\datasheets\keysight_mxr_rtsa"
FILES = {
    "1115": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-15-00101.pdf",
    "1130": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-30-00406.pdf",
    "1140": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-40-00105.pdf",
    "1151": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-51-00102.pdf",
}
ITEMS = ["adding manual markers where a Y marker", "Variable Length Segmented mode to support ending", "FUNCtion<N>:FFT:START", "GLAYout", "Increases the maximum number of segments per channel to 31K", "HW Mask Test", "Adds hardware-accelerated Mask Test", "Out Of HW Mask Resources"]


def norm(s):
    s = s.replace("\u201c", '"').replace("\u201d", '"').replace("\u2019", "'").replace("\u2018", "'")
    s = s.replace("\u2013", "-").replace("\u2014", "-")
    s = re.sub(r"\s+", " ", s)
    return s


docs = {k: pymupdf.open(SRC + "\\" + v) for k, v in FILES.items()}
ptxt = {k: [norm(d[i].get_text()) for i in range(d.page_count)] for k, d in docs.items()}
print("%-72s %6s %6s %6s %6s" % ("item", "11.15", "11.30", "11.40", "11.51"))
for it in ITEMS:
    key = norm(it)
    row = []
    for k in ["1115", "1130", "1140", "1151"]:
        pages = [str(i + 1) for i, t in enumerate(ptxt[k]) if key in t]
        if not pages:
            # try across a page break (only the start of the key is needed on the first page)
            for i in range(len(ptxt[k]) - 1):
                joined = ptxt[k][i] + " " + ptxt[k][i + 1]
                if key in joined:
                    pages.append("%d-%d" % (i + 1, i + 2))
                    break
        row.append(",".join(pages) if pages else "-")
    print("%-72s %6s %6s %6s %6s" % (it[:72], *row))

