import re
import pymupdf

SRC = r"<notes folder>\sources\datasheets\keysight_mxr_rtsa"
FILES = {
    "1115": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-15-00101.pdf",
    "1130": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-30-00406.pdf",
    "1140": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-40-00105.pdf",
    "1151": "Keysight_Infiniium-UXR-MXR-EXR-Release-Notes-11-51-00102.pdf",
}
ITEMS = [
    "Spectrum Control - s new option for FFT",
    "Individual channel Bandpass filter",
    "Speeds up FFTs running on large waveforms",
    "Spectrum Analysis (DDC) data",
    "Horizontal gating right-click shortcut",
    "FFT:STARt command",
    "FFT Marker DeltaY",
    "FFT Power Spectral Density function is reporting",
    "RTSA mode has an intermittent bug",
    "Global Gating Function",
    "Invalid CF and Span controls",
    "Channel filters are not updated to the new sample rate",
    "Track RF Marker",
    "Start and Stop frequency controls show up in RTSA",
    "second channel in RTSA mode",
    "defect with gated functions",
    "FFT function rendering in the main graticule",
    "FFT math functions enabled on 8 channels",
    "frequency axis labels in Hardware DDC mode",
    "square root of power spectral density",
    "enable a gated FFT",
    "switching between Scope and RTSA mode",
    "editing RTSA masks",
    "Get Image for RTSA mode",
    "FFT vertical marker units",
    "Frequency Mask Trigger \"OK\" button",
    "y-marker defects in RTSA mode",
    "Default Setup for RTSA mode",
    "bad waveform data in RTSA mode",
    "D9010WSAA",
    "D9020WSAA",
    "IF Magnitude Trigger which is a trigger mode",
    "Total Harmonic Distortion FFT measurement",
    "mmWave Extension Bandwidth Windows (Frequency Extension signal type)",
    ":FUNCtion<F>:ADEMod",
    ":MEASure:FFT:THDistortion",
    "FFT channel power and power spectral density",
    "tracking RF markers for the Phase Noise plot",
    "Adds hardware-accelerated Mask Test",
    "Concave Mask",
    "streaming support for the \":WAVeform:DATA\"",
    "RTSA bandwidth enabled by the \"demoall\" license",
    "Frequency Mast Trigger mask",
    "Center Frequencies > 10GHz",
    "showing \"-N.N\" result",
    "switching to RTSA (Real Time Spectrum Analyzer) mode",
    "variable length segmented mode for use by the PathWave",
    "IF magnitude trigger for use with Digital Down Conversion",
    "Zone Trigger support for FFT Magnitude and Multiply",
    "Zone Trigger support for the following functions, FFT Magnitude",
    "Color Grade Legend",
    "GLAYout",
    "delta Y markers that was found on the MXR 8-channel",
    "rotation error in VSA up to 50 KHz",
    "RTSA color scheme",
    "FMT does not appear on screen",
    "DDC 2GHz span",
    "RTSA on channels 5-8",
    "segmented acquisitions with HW DDC",
    "Added Real Time Spectrum Analyzer (RTSA)",
    "Added Frequency Mask Trigger for RTSA",
    "Added HW DDC",
    "Added frequency extension for HW DDC",
    "rotation error in VSA up to 500 KHz",
    "mmWave Extension Badnwidth Window",
    "Hardware Accelerated Digital Down Conversion",
    "2 GHz bandwidth DDC option",
    "spurs in the FFT",
    "mmWave Configurable Bandwidth Window",
    "FFT error that occurs at low frequency",
]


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
