import sys
import re
import pymupdf

# Usage: locate_terms.py <pdf>
# Prints, for each search term, the 1-based PDF pages whose extracted text contains it.
# Used only to locate pages; every number in the report is read from rendered page images.
pdf = sys.argv[1]
terms = [
    r'\bbit', r'12-bit', r'\bMCS\b', r'list', r'live', r'dead', r'preset', r'gate', r'gating',
    r'stabiliz', r'channels', r'1024', r'8192', r'spectrum', r'oscilloscope', r'scope',
    r'baseline', r'BLR', r'RTD', r'rise time', r'scint', r'PUR', r'pile', r'threshold',
    r'SCA', r'stream', r'counter', r'MHz', r'ADC', r'DAC', r'FPGA', r'DP5-X', r'PX5', r'PC5',
    r'DP5\b', r'X-123', r'Gamma-Rad5', r'TB-?5', r'MCA', r'fine gain', r'coarse',
    r'pole', r'zero', r'clamp', r'offset', r'filter', r'anti', r'Nyquist', r'LaBr', r'CsI',
    r'BGO', r'resolution', r'FWHM', r'throughput', r'cps', r'temperature', r'AD592',
    r'HV', r'Spartan', r'Xilinx', r'Actel', r'Altera', r'U11', r'op-?amp', r'AD8', r'OPA',
    r'LT\d', r'THS', r'AD9', r'Delta', r'auto', r'calibrat', r'non-trap', r'ONE SHOT',
    r'ICR', r'AUX', r'firmware', r'programmer', r'protocol', r'packet', r'I2C',
]
d = pymupdf.open(pdf)
texts = [d[i].get_text() for i in range(d.page_count)]
for t in terms:
    rx = re.compile(t, re.IGNORECASE)
    hits = [str(i + 1) for i, tx in enumerate(texts) if rx.search(tx)]
    print(f'{t!r}: {", ".join(hits) if hits else "-"}')
