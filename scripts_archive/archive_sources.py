"""Copy every file downloaded for the note into sources/ under readable names, and write a manifest with sizes and
SHA-256 sums.

Usage: python archive_sources.py <new_dir> <old_dir> <fetch_dir> <dest_dir>
  new_dir    working folder of the 25 Nov 2026 session (schematics, data sheets, Moku PDFs, snapshots, photo)
  old_dir    working folder of the 21-22 Nov 2026 session (MHO data sheets, UG470, GitHub issue data, Flickr page)
  fetch_dir  folder where the web fetcher stored the papers it downloaded
  dest_dir   the note's sources/ folder
The source locations are arguments so that this archived copy holds no machine-specific paths.
"""

import glob
import hashlib
import os
import shutil
import sys

new, old, fetch, dest = sys.argv[1:5]

MAP = [
    # (root, relative source, destination relative to dest)
    (new, "afg/AFG_DHO914S_V2.pdf", "schematics/AFG_DHO914S_V2.pdf"),
    (new, "afg_v1/AFG_DHO914S_V1.pdf", "schematics/AFG_DHO914S_V1.pdf"),
    (new, "afg_v1/AFG_DHO914S_V1.jpg", "schematics/AFG_DHO914S_V1.jpg"),
    (new, "dl_ad9744b/AD9744_rlocman.pdf", "datasheets/ADI_AD9744_RevC.pdf"),
    (new, "dl_ad8009b/AD8009_chipsmall.pdf", "datasheets/ADI_AD8009_RevF.pdf"),
    (new, "dl_ths/ths3095.pdf", "datasheets/TI_THS3091_THS3095_SLOS423K.pdf"),
    (new, "dl_tp1282/TP1282.pdf", "datasheets/3PEAK_TP1281_TP1282_TP1284_RevA2.pdf"),
    (new, "dl_dho900/DHO900.pdf", "datasheets/Rigol_DHO900_DataSheet_DSA37101-1110_2023-07.pdf"),
    (old, "mho_ds/MHO900-DataSheet.pdf", "datasheets/Rigol_MHO900_DataSheet_DSA46102-1110.pdf"),
    (old, "mho_ds/MHO98-DataSheet.pdf", "datasheets/Rigol_MHO98_DataSheet.pdf"),
    (new, "ds190/ds190.pdf", "datasheets/AMD_Xilinx_DS190_Zynq-7000_Overview_v1.11.1.pdf"),
    (old, "ug470/ug470.pdf", "datasheets/AMD_Xilinx_UG470_7Series_Configuration_v1.10.pdf"),
    (fetch, "webfetch-1795647057278-2v2j3h.pdf", "papers/Neuhaus_PyRPL_arXiv2310.00086.pdf"),
    (fetch, "webfetch-1795647295810-te0c0t.pdf", "papers/Shaw_Fredrick_Diddams_2019_OSAContinuum_comb_stabilization.pdf"),
    (fetch, "webfetch-1795647348261-nth6zk.pdf", "papers/Stimpson_2019_RSI_open_source_HF_lock-in.pdf"),
    (fetch, "webfetch-1795647652894-gmyc54.pdf", "papers/CardenasOlaya_ADC_characterization_PM_AM_noise.pdf"),
    (fetch, "webfetch-1795647653651-3cyh69.pdf", "papers/CardenasOlaya_RedPitaya_internal_PLL_noise_abstract.pdf"),
    (fetch, "webfetch-1795647769260-4pz6j7.pdf", "papers/Eow_Yap_2021_MJFAS_FPGA_EPR.pdf"),
    (new, "flickr_hdo4000/HDO4000_teardown_DSC05853.jpg", "photos/EEVblog_HDO4000_teardown_DSC05853.jpg"),
    (new, "flickr_hdo4000/row.png", "photos/EEVblog_HDO4000_DSC05853_ADC_markings_crop.png"),
    (new, "web/xdma.html", "web_pages/AMD_XDMA_v4.2_resource_utilization.html"),
    (old, "flickr/page1.html", "web_pages/Flickr_EEVblog_MHO98_teardown_photo_page.html"),
    (new, "dl_rl/rl_9744.html", "web_pages/radiolocman_AD9744_page.html"),
    (new, "snap/oos_dekajoule_2ef7ea13.zip", "code/oos_dekajoule_2ef7ea13.zip"),
    (new, "snap/oos_dekajoule_81158008.zip", "code/oos_dekajoule_81158008.zip"),
    (new, "snap/oos_yottabyte_18d31638.zip", "code/oos_yottabyte_18d31638.zip"),
    (new, "snap/nextpnr-xilinx_bc9b234.zip", "code/nextpnr-xilinx_bc9b234.zip"),
]
for f in sorted(glob.glob(os.path.join(new, "moku_pdfs", "*.pdf"))):
    MAP.append((new, os.path.relpath(f, new), "moku/" + os.path.basename(f)))
for f in sorted(glob.glob(os.path.join(old, "mho_issues", "*.json"))):
    MAP.append((old, os.path.relpath(f, old), "data/github_dekajoule_oos_issues/" + os.path.basename(f)))
# Zurich Instruments pages saved by the survey behind Section 5.12 (added 25 Nov 2026)
for f in sorted(glob.glob(os.path.join(new, "dl", "html", "*.html"))):
    MAP.append((new, os.path.relpath(f, new), "zurich/pages/" + os.path.basename(f)))
for f in sorted(glob.glob(os.path.join(new, "dl", "docs", "*.html"))):
    MAP.append((new, os.path.relpath(f, new), "zurich/manual_pages/" + os.path.basename(f)))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


rows, missing, total = [], [], 0
for root, rel, out in MAP:
    src = os.path.join(root, rel)
    if not os.path.isfile(src):
        missing.append(rel)
        continue
    dst = os.path.join(dest, out)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if not (os.path.isfile(dst) and os.path.getsize(dst) == os.path.getsize(src)):
        shutil.copy2(src, dst)  # files already archived at the same size are left alone
    size = os.path.getsize(dst)
    total += size
    rows.append((out.replace(os.sep, "/"), size, sha256(dst)))

# The manifest covers every file in dest, including files that other work added there by hand.
listed = []
for base, _dirs, files in os.walk(dest):
    for name in files:
        rel = os.path.relpath(os.path.join(base, name), dest).replace(os.sep, "/")
        if rel in ("README.md", "MANIFEST.tsv"):
            continue
        listed.append(rel)
with open(os.path.join(dest, "MANIFEST.tsv"), "w", encoding="utf-8", newline="\n") as fh:
    fh.write("file\tbytes\tsha256\n")
    for rel in sorted(listed):
        p = os.path.join(dest, rel)
        fh.write(f"{rel}\t{os.path.getsize(p)}\t{sha256(p)}\n")
print(f"mapped {len(rows)} files, {total / 1e6:.1f} MB; manifest lists {len(listed)} files; missing: {missing or 'none'}")
