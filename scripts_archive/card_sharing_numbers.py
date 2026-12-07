"""Numbers of the main note's Section 5.16 (sharing the SD card with the stock system).

Inputs, all read from public sources:
- asset sizes of OOS release v0.2.3 (27 Nov 2026, GitHub release page / API): the .GEL, the .img and the .oosupd;
- the card layout of OOS docs/boot.md ("Card layout"): start sectors (LBA, 512 bytes each) of the regions;
- the rescue set of OOS docs/install-usb.md section 3: the first 36 MiB of the card, boot and recovery as whole
  partitions;
- the number of image writes per update from OOS docs/update.md ("Card layout used", "Staged handoff").

Prints each derived number with its formula, so that the note's substitutions can be checked line by line.
Usage: python card_sharing_numbers.py
"""

MiB = 1024 ** 2
GiB = 1024 ** 3

# release v0.2.3 asset sizes in bytes
GEL = 30_844_673
IMG = 47_009_792
OOSUPD = 47_010_137

# card layout, absolute LBA (docs/boot.md)
LBA = dict(idb=64, resource=40960, kernel=73728, boot=122880, recovery=188416, backup=319488, cache=548864,
           rigol=5047360, userdata=6299648)
SECTOR = 512


def show(label, value, formula=""):
    print(f"{label:58s} {value}" + (f"   [{formula}]" if formula else ""))


print("-- release files")
show("header of the .oosupd (bytes)", OOSUPD - IMG, "OOSUPD - IMG")
show("ratio .GEL / .oosupd", f"{GEL / OOSUPD:.4f}", "GEL / OOSUPD")
show(".GEL smaller by (%)", f"{100 * (1 - GEL / OOSUPD):.1f}", "100 (1 - GEL/OOSUPD)")
show("image in sectors (padded to whole sectors?)", f"{IMG / SECTOR}", "IMG / 512")

print("-- documented header lines of an .oosupd, with the v0.2.3 field widths (docs/update.md)")
lines = ["OOS-UPDATE 1", "target dho900-recovery", "build 20261127-144137 kernel 6.12.115+", "kernel 6.12.115+",
         f"size {IMG}", "sha256 " + "0" * 64, "key " + "0" * 16, "sig " + "0" * 128, ""]
base = sum(len(s) + 1 for s in lines)
show("documented nine lines (bytes, with newlines)", base)
show("the same plus the signed line 'trial kexec'", base + len("trial kexec") + 1)

print("-- card regions")
show("loader and tables, LBA 64 to 40959 (MiB)", f"{(LBA['resource'] - LBA['idb']) * SECTOR / MiB:.2f}")
show("backup: stock copy | rollback slot | /oos (MiB)",
     f"{32} | {(516096 - 385024) * SECTOR // MiB} | {(LBA['cache'] - 516096) * SECTOR // MiB}",
     "slot from LBA 385024, /oos from LBA 516096")
show("backup start + 32 MiB (LBA)", LBA["backup"] + 32 * MiB // SECTOR)
show("backup start + 96 MiB (LBA)", LBA["backup"] + 96 * MiB // SECTOR)
show("cache to frp, LBA 548864 to 5047359 (GiB)", f"{(LBA['rigol'] - LBA['cache']) * SECTOR / GiB:.3f}")
show("rescue set without the calibration (MiB)", 36 + 32 + 64, "card head + boot + recovery")
show("recovery.bin over /oos", 64 / 16, "64 MiB / 16 MiB")

print("-- card writes per update, W = k S_img (Eq. 69)")
S = IMG / 1e6
for k in (2, 3):
    show(f"k = {k}: W (MB)", f"{k * S:.1f}", f"{k} x {S:.1f} MB")
N, C = 100, 32e3  # updates; card capacity in MB (32 GB)
for k in (2, 3):
    show(f"N = {N} updates, k = {k}: N W (GB)", f"{N * k * S / 1e3:.2f}")
    show(f"   as a share of one full write of a 32 GB card", f"{N * k * S / C:.3f}", "N W / C")

print("-- memory while unwrapping a .GEL in OOS")
show("body + inflated package (MB)", f"{(GEL + OOSUPD) / 1e6:.1f}", "GEL + OOSUPD")

print("-- size bounds of an OOS image (docs/boot.md, 'Image format the stock loader accepts in recovery')")
REC = 64 * MiB
show("recovery partition (bytes)", REC, "64 MiB")
show("v0.2.3 image as a share of recovery", f"{IMG / REC:.4f}", "IMG / 64 MiB")
show("headroom in recovery (MiB)", f"{(REC - IMG) / MiB:.2f}", "(64 MiB - IMG) / MiB")
k_end = 0x00200000 + 0x3800000
k_max = k_end - 0x00280000
show("kernel window end", hex(k_end), "0x00200000 + 0x3800000")
show("largest kernel (bytes, MiB)", f"{k_max} = {hex(k_max)} = {k_max / MiB:.2f} MiB", "end - 0x00280000")
show("ramdisk + device tree below (MiB)", f"{0x3000000 / MiB:.0f}", "0x3000000")
show("web upload limit (bytes)", 70 * MiB, "70 MiB")
show("staged kexec payload ceiling (bytes)", 90 * MiB, "90 MiB")

print("-- transfer at 100 Mbit/s, t = 8 S / R")
R = 100e6
show(".oosupd (s)", f"{8 * OOSUPD / R:.2f}")
show(".GEL (s)", f"{8 * GEL / R:.2f}")
