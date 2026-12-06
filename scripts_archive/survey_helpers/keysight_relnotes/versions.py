import re
import pymupdf

SRC = r"<notes folder>\sources\datasheets\keysight_mxr_rtsa"
FILES = {
    "1115": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-15-00101.pdf",
    "1130": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-30-00406.pdf",
    "1140": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-40-00105.pdf",
    "1151": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-51-00102.pdf",
}
for key, name in FILES.items():
    d = pymupdf.open(SRC + "\\" + name)
    print("=" * 70)
    print(key, "pages", d.page_count)
    for i in range(d.page_count):
        t = d[i].get_text()
        lines = [l.strip() for l in t.splitlines()]
        for j, l in enumerate(lines):
            if re.match(r"^Version\s+\d", l) or re.match(r"^(Known|Limitations|Bug Fixes|Enhancements|New Features|Fixed|Issues|Release Date|Released Date)", l, flags=re.I):
                print("  p%-3d %s" % (i + 1, l[:90]))
