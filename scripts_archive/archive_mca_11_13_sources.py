"""Files the sources of Sections 11-13 of MCA_implementation_plan.md under sources/: copies each file once, adds its
size and SHA-256 to sources/MANIFEST.tsv, and adds a row to the datasheets/ or papers/ table of sources/README.md,
keeping that file's line endings. Files already present with the same hash are left alone.

Usage: python archive_mca_11_13_sources.py <work dir> <downloads dir>
<work dir> holds the downloads of the research for these sections, in the subfolders named below; <downloads dir>
holds the files that the user supplied.
"""
import hashlib
import shutil
import sys
from pathlib import Path

NOTES = Path(__file__).resolve().parent.parent
SRC = NOTES / "sources"
USED = "MCA plan, Section"

# (destination under sources/, origin key, relative path, what it is, where it came from, where it is used)
FILES = [
    ("datasheets/Amptek_DP5_UserManual_B0_2016-12.pdf", "work", "preamp_ref/downloads/amptek_dp5_user_manual_b0.pdf",
     "Amptek DP5 digital pulse processor, user manual (PDF of 8 Dec 2016): prefilter, high-pass, gains, high-rate "
     "setting, schematics", "web.archive.org copy (20230803093953) of amptek.com's dp5-user-manual-b0.pdf", "12"),
    ("datasheets/Amptek_PX5_UserManual_B2_2018-09.pdf", "work", "preamp_ref/downloads/amptek_px5_user_manual_b2.pdf",
     "Amptek PX5 user manual Rev B2: its ADA4898-1 input follower (p. 7)",
     "web.archive.org copy (20240627170500) of amptek.com's px5-user-manual-b2.pdf", "12"),
    ("datasheets/Amptek_Digital_Products_Programmers_Guide_B3_2020-02.pdf", "work",
     "xrf_ref/downloads/amptek_amptek-digital-products-programmers-guide-b3.pdf",
     "Amptek Digital Products Programmer's Guide Rev B3: peaking times, fast channel, pile-up and rise-time "
     "discrimination settings", "amptek.com document library, amptek-digital-products-programmers-guide-b3.pdf",
     "12"),
    ("datasheets/Amptek_DP5_Product_Migration_Guide_B4_2009.pdf", "user", "DP5 Product Changes B4.pdf",
     "Amptek DP5 product migration guide Rev B4: gains, clocks, readout pause, PC5 interlock", "supplied by the user",
     "12"),
    ("datasheets/Amptek_DP5G_UserManual_A1_2016-03.pdf", "user", "DP5G User Manual.pdf",
     "Amptek DP5G user manual Rev A1: the scintillator version with a charge amplifier", "supplied by the user", "12"),
    ("datasheets/Amptek_FAST_SDD_25mm2_Specifications.pdf", "work", "preamp_ref/downloads/amptek_fastsdd_25mm2_specs.pdf",
     "Amptek FAST SDD 25 mm² specifications: 3.6 mV/keV, reset feedback, 1 kΩ maximum load, 35 ns rise (p. 2)",
     "web.archive.org copy of amptek.com's fastsdd-25mm2-specs.pdf", "12"),
    ("datasheets/Amptek_XR100_FAST_SDD_25_UserManual_B2.pdf", "work",
     "preamp_ref/downloads/amptek_xr100_fastsdd_25_user_manual_b2.pdf",
     "Amptek XR-100 FAST SDD user manual: sensitivity, reset range, rise time, resolution (p. 6)",
     "web.archive.org copy of amptek.com's xr100-fastsdd-25-user-manual-b2.pdf", "12"),
    ("datasheets/Amptek_XR100CR_SiPIN_UserManual_B2.pdf", "work", "preamp_ref/downloads/amptek_xr100_cr_user_manual_b2.pdf",
     "Amptek XR-100CR Si-PIN user manual: sensitivity and reset range (p. 6)",
     "web.archive.org copy of amptek.com's xr100-cr-user-manual-b2.pdf", "12"),
    ("datasheets/Amptek_XR100_CdTe_UserManual_B2.pdf", "work", "preamp_ref/downloads/amptek_xr100_cdte_user_manual_b2.pdf",
     "Amptek XR-100 CdTe user manual: sensitivity and reset range (p. 6)",
     "web.archive.org copy of amptek.com's xr100-cdte-user-manual-b2.pdf", "12"),
    ("datasheets/Amptek_FAQ_High_Rate_FAST_SDD_2020.pdf", "work",
     "preamp_ref/downloads/amptek_high_rate_performance_fastsdd_2020.pdf",
     "Amptek, \"FAQ: High Rate Performance in Amptek FAST SDD Detectors\": the 15 µs reset lockout (p. 4)",
     "web.archive.org copy of amptek.com's high-rate-performance-fastsdd-2020.pdf", "12"),
    ("datasheets/XIA_Pixie-500e_UsersManual_2014-11-28.pdf", "work",
     "psd_digital/downloads/XIA-Pixie-500e-MAN-Users-Manual-2014-11-28.pdf",
     "XIA Pixie-500 Express user's manual V3.30: 500 MSa/s, 14 bits, four samples per clock (Sections 1, 5.2)",
     "XIA LLC's Pixie-500e download page", "11"),
    ("datasheets/XIA_Pixie-500e_TN_Pulse_Shape_Analysis_2014-09-01.pdf", "user",
     "XIA-Pixie-500e-TN-Pulse-Shape-Analysis-2014-09-01.pdf",
     "XIA, \"Pixie-500 Express Manual Extension: Pulse Shape Analysis Functions\": the PSA sums and their defaults",
     "supplied by the user", "11"),
    ("datasheets/ADI_ADA4896-2_ADA4897-1_ADA4897-2_RevB.pdf", "work", "preamp_ref/downloads/ds_ADA4896-2_4897-1_4897-2.pdf",
     "ADA4897-1 low-noise amplifier, Rev. B: 1 nV/√Hz, 81 ns overdrive recovery (p. 3)",
     "web.archive.org copy of analog.com's data sheet", "12"),
    ("datasheets/TI_OPA698_SBOS258E.pdf", "work", "preamp_ref/downloads/ds_OPA698.pdf",
     "OPA698 voltage-limiting amplifier, SBOS258E: limiter recovery 1 ns, 15.5 mA (p. 5)",
     "https://www.ti.com/lit/ds/symlink/opa698.pdf", "12"),
    ("datasheets/onsemi_BAV99L.pdf", "work", "dl_bav99/BAV99_onsemi.pdf",
     "BAV99L switching diode pair: 1.5 pF and 6 ns at most per diode, forward curves at seven temperatures, "
     "capacitance curve (p. 2)", "https://www.onsemi.com/download/data-sheet/pdf/bav99lt1-d.pdf", "12"),
    ("datasheets/Nexperia_BAV199.pdf", "work", "preamp_ref/downloads/ds_BAV199_nexperia.pdf",
     "BAV199 low-leakage double diode: forward voltage from 1 mA, 2 pF, 0.8-3 µs recovery (Table 7)",
     "web.archive.org copy of assets.nexperia.com's BAV199.pdf", "12"),
    ("datasheets/onsemi_MMBT3904L.pdf", "work", "preamp_ref/downloads/ds_MMBT3904_onsemi.pdf",
     "MMBT3904L transistor: base-emitter voltage against current (Figure 19), capacitances (Figure 3, p. 2)",
     "https://www.onsemi.com/download/data-sheet/pdf/mmbt3904lt1-d.pdf", "12"),
    ("papers/Redus_Huber_Sperry_2008_IEEE_NSS_DP5_dead_time.pdf", "user",
     "Dead_time_correction_in_the_DP5_digital_pulse_processor.pdf",
     "R. Redus, A. Huber, D. Sperry, \"Dead time correction in the DP5 digital pulse processor\", IEEE NSS 2008, "
     "doi:10.1109/NSSMIC.2008.4775075 (licensed copy, private reference)", "supplied by the user", "12"),
    ("papers/Rodrigues_2020_arXiv2004.11499_Fano_SkipperCCD.pdf", "work",
     "preamp_ref/downloads/fano_rodrigues_skipperccd_arxiv2004.11499.pdf",
     "D. Rodrigues et al., \"Absolute measurement of the Fano factor using a Skipper-CCD\" (Table III)",
     "https://arxiv.org/pdf/2004.11499", "12"),
    ("papers/Kotov_Neal_OConnor_2018_Fano_185K_OSTI1456908.pdf", "work",
     "preamp_ref/downloads/fano_kotov_185K_osti1456908.pdf",
     "I. V. Kotov, H. Neal, P. O'Connor, pair creation energy and Fano factor of silicon at 185 K (accepted "
     "manuscript)", "https://www.osti.gov/servlets/purl/1456908", "12"),
    ("papers/Asztalos_2016_NIMA806_PSA_fast_scintillators.pdf", "work",
     "psd_digital/downloads/XIA_pub_2016-asztalos-psa-fast-scintillators-for-digitizers.pdf",
     "S. Asztalos et al., NIM A 806 (2016) 132, doi:10.1016/j.nima.2015.08.023: Pixie-500 Express PSA gates and "
     "figures of merit", "XIA LLC publications page", "11"),
    ("papers/Fontana_2020_JINST_digitizers_vs_scopes_arXiv2006.01600.pdf", "work",
     "psd_digital/downloads/arXiv2006.01600_digitizers_vs_scopes.pdf",
     "C. L. Fontana et al., JINST 15 (2020) P06020: digitizers against low-cost oscilloscopes (Table 2)",
     "https://arxiv.org/pdf/2006.01600", "11"),
    ("papers/Wen_2020_JINST_LaBr3_alpha_gamma_arXiv2002.00570.pdf", "work",
     "psd_digital/downloads/arXiv2002.00570_LaBr3_alpha_gamma.pdf",
     "J. Wen et al., JINST 15 (2020) P02004: linear classification against charge comparison on LaBr3:Ce "
     "(Section 5.1, p. 14)", "https://arxiv.org/pdf/2002.00570", "11"),
    ("papers/Soderstrom_2008_NIMA594_digital_PSD_arXiv0805.0692.pdf", "work",
     "psd_classic/downloads/arxiv_0805.0692_digital_PSD_vs_analog.pdf",
     "P.-A. Söderström et al., NIM A 594 (2008): digital against analog pulse-shape discrimination (Figure 12)",
     "https://arxiv.org/pdf/0805.0692", "11"),
    ("papers/Cerny_2004_NIMA527_charge_comparison_arXiv_nucl-ex_0311022.pdf", "work",
     "psd_classic/downloads/arxiv_nucl-ex_0311022_charge_comparison_small_LS.pdf",
     "J. Černý et al., NIM A 527 (2004) 512: charge comparison with a small liquid scintillator (Section 2.3)",
     "https://arxiv.org/pdf/nucl-ex/0311022", "11"),
    ("papers/Aryaeinejad_2005_INL_PSD_digital_analog.pdf", "work", "psd_digital/downloads/INL_3394890_Aryaeinejad2005.pdf",
     "R. Aryaeinejad et al., IEEE NSS 2005 (INL report): digital and analog n-γ discrimination, the Canberra 2160A "
     "(Table II)", "Idaho National Laboratory publication 3394890", "11"),
    ("papers/Ortec_AN34_Experiments_in_Nuclear_Science.pdf", "work",
     "psd_classic/downloads/ortec_AN34_experiments_in_nuclear_science_master.pdf",
     "Ortec AN34, \"Experiments in Nuclear Science\" (table of contents)", "ortec-online.com", "13"),
    ("papers/Ortec_neutron_gamma_discrimination_stilbene_liquid.pdf", "work",
     "psd_classic/downloads/ortec_techpaper_neutron_gamma_discrimination_stilbene_liquid.pdf",
     "Ortec, \"Neutron-gamma discrimination with stilbene and liquid scintillators\": the 552's rise-time method",
     "ortec-online.com", "11"),
]


def sha256(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    work, user = Path(sys.argv[1]), Path(sys.argv[2])
    manifest = SRC / "MANIFEST.tsv"
    listed = {ln.split("\t")[0] for ln in manifest.read_text(encoding="utf-8").splitlines()[1:] if ln.strip()}
    new_manifest, rows = [], {"datasheets": [], "papers": []}
    for dest, kind, rel, what, origin, sec in FILES:
        src = (work if kind == "work" else user) / rel
        out = SRC / dest
        if out.exists() and sha256(out) == sha256(src):
            print("present:", dest)
        else:
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, out)
            print("filed:", dest)
        if dest not in listed:
            new_manifest.append(f"{dest}\t{out.stat().st_size}\t{sha256(out)}")
            rows[dest.split("/")[0]].append(f"| `{Path(dest).name}` | {what} | {origin} | {USED} {sec} |")
    if new_manifest:
        text = manifest.read_text(encoding="utf-8")
        if not text.endswith("\n"):
            text += "\n"
        manifest.write_text(text + "\n".join(new_manifest) + "\n", encoding="utf-8", newline="\n")
    readme = SRC / "README.md"
    raw = readme.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.replace("\r\n", "\n").split("\n")
    for table, add in rows.items():
        if not add:
            continue
        head = lines.index(f"## {table}/")
        i = head + 1
        while i < len(lines) and not lines[i].startswith("|"):
            i += 1
        while i < len(lines) and lines[i].startswith("|"):
            i += 1
        lines[i:i] = add
    readme.write_bytes(nl.join(lines).encode("utf-8"))
    print(len(new_manifest), "manifest rows and", sum(len(v) for v in rows.values()), "README rows added")


if __name__ == "__main__":
    main()
