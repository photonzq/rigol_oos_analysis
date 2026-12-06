import re
import pymupdf

SRC = r"<notes folder>\sources\datasheets\keysight_mxr_rtsa"
d = pymupdf.open(SRC + r"\Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-51-00102.pdf")
pat = re.compile(r"RTSA|spectr|DDC|down.?conver|FFT|mask|center freq|centre freq|\bspan\b|RBW|resolution band|"
                 r"density|marker|persistence|\bIQ\b|I/Q|zoom|frequency ext|extension|vector signal|89600|VSA|"
                 r"spectrogram|waterfall|intercept|overlap|ASIC|decimat|baseband|frequency domain|\bIF\b|demod|"
                 r"carrier|\bRF\b|band ?pass|bandwidth|Hann|Blackman|flat ?top|Kaiser|window (type|function)|"
                 r"color grade|colour|NCO|mixer|tune|tuning|realtime spec|real.?time spec|Hz", re.I)
for i in range(40, d.page_count):
    lines = [l.strip() for l in d[i].get_text().splitlines() if l.strip()]
    text = " ".join(lines)
    # split into bullet items roughly
    items = re.split(r"\s(?=[\u25aa\uf0a7\u2022\u2013])", text)
    for it in items:
        if pat.search(it):
            print("p%d: %s" % (i + 1, it[:400]))

