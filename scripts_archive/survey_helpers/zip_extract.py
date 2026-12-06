"""Copy named text files out of an archived source snapshot (zip) into a folder, for reading.

Usage: python -I zip_extract.py <snapshot.zip> <out_dir> <member> [<member> ...]
Each member is written as its path with "/" replaced by "__". Used to read the rear-USB-port files of the OOS snapshot
(ADR 0080, docs/usb-device.md, ui/remote/src/usbtmc_device/ffs.rs) for the USB answer of 26 Nov 2026.
"""

import os
import sys
import zipfile

path, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
with zipfile.ZipFile(path) as z:
    for name in sys.argv[3:]:
        data = z.read(name).decode("utf-8", "replace")
        with open(os.path.join(out, name.replace("/", "__")), "w", encoding="utf-8") as fh:
            fh.write(data)
        print(name, len(data.splitlines()), "lines")
