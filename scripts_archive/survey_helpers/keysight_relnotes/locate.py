import re
import sys
import pymupdf

SRC = r"<notes folder>\sources\datasheets\keysight_mxr_rtsa"
OUT = r"<work folder>\relnotes"
FILES = {
    "1115": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-15-00101.pdf",
    "1130": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-30-00406.pdf",
    "1140": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-40-00105.pdf",
    "1151": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-51-00102.pdf",
}
TERMS = [
    r"RTSA", r"real.?time spectrum", r"spectrum", r"spectral", r"DDC",
    r"down.?conver", r"FFT", r"mask", r"MXR2RTSA", r"MXR2FRE", r"D9010",
    r"center frequency", r"centre frequency", r"\bspan\b", r"RBW",
    r"resolution bandwidth", r"density", r"marker", r"window", r"persistence",
    r"\bI/?Q\b", r"zoom", r"frequency extension", r"vector signal", r"89600",
    r"VSA", r"spectrogram", r"waterfall", r"probability of intercept", r"\bPOI\b",
    r"overlap", r"ASIC", r"decimat", r"baseband", r"frequency domain",
    r"known issue", r"limitation", r"fixed", r"Table of Contents", r"Contents",
]

for key, name in FILES.items():
    d = pymupdf.open(SRC + "\\" + name)
    print("=" * 80)
    print(key, name, "pages:", d.page_count)
    with open(OUT + "\\_text_" + key + ".txt", "w", encoding="utf-8") as f:
        for i in range(d.page_count):
            t = d[i].get_text()
            f.write("\n\n######## PAGE INDEX %d (1-based %d) ########\n" % (i, i + 1))
            f.write(t)
    for term in TERMS:
        hits = []
        for i in range(d.page_count):
            t = d[i].get_text()
            n = len(re.findall(term, t, flags=re.IGNORECASE))
            if n:
                hits.append("%d(%d)" % (i + 1, n))
        if hits:
            print("  %-28s %s" % (term, " ".join(hits)))
