# Reading of the converters' and the Spartan-II's data sheets (28 Nov 2026)

Four readers each read one document completely, rendering every page to PNG at 160 dpi (higher for small text) and
reading the images, and reported as text; this file records their findings in the form they were used, with the
spot checks made afterwards at source. The data sheets are filed in `sources/datasheets/` (ADI_AD9235_RevD.pdf,
ADI_AD9236_RevC.pdf, ADI_AD9238_RevD.pdf, Xilinx_DS001_Spartan-II_v2.9.pdf). Page numbers are the PDFs' 1-based page
numbers, which equal the printed ones in all four documents. Values marked "read off" come from plots (vector paths
or pixel scans), with the reader's stated uncertainty.

Where the parts sit: the DP5 User Manual's board photograph (p. 2; board DP5-Z01 Rev B0, 03/08) shows an
AD9236BRUZ-80 with the marking #0724, read by zooming into the embedded 640 × 438 photograph; the DP4's AD9235BRU-20
and XC2S150 "5C" were read by the user on a photograph of the DP4's board, which is not on file.

## AD9236 (DP5), Rev. C, 2/13, 36 pages

- Ordering guide (p. 34): AD9236BRUZ-80 and BRUZRL7-80 (28-lead TSSOP, RU-28), BCPZ-80 and BCPZRL7-80 (32-lead
  LFCSP, CP-32-7), all −40 to +85 °C. The only suffix defined is Z = RoHS compliant; the spec tables are headed
  AD9236BRU/AD9236BCP. The non-Z AD9236BRU-80 is not in the Rev. C guide.
- Input (Table 1, p. 3): span 1 V p-p at VREF = 0.5 V, 2 V p-p at VREF = 1.0 V; 7 pF per input pin; differential or
  single-ended (p. 14), single-ended SNR little affected with matched source impedances (p. 15); 3 dB SNR loss from the
  2 V to the 1 V span (p. 14); common mode VREF/2 to (AVDD + VREF)/2.
- Clock (Table 4, p. 6): maximum 80 MSPS; minimum 1 MSPS (typical only; defined on p. 8 as the rate at which the SNR
  drops by no more than 3 dB); pulse widths 4.0 ns min with the duty-cycle stabilizer; aperture delay 1.0 ns; aperture
  jitter 0.3 ps rms; pipeline 7 cycles.
- AC (Table 2, p. 4; 80 MSPS, 2 V p-p differential, AIN = −0.5 dBFS, DCS off), SNR / SINAD / ENOB / worst harmonic /
  SFDR:
  - 2.4 MHz, full temperature (VI): 68.6 min / 68.4 min / 11.1 min / −75.6 max / 75.6 min;
  - 2.4 MHz, 25 °C (V): 70.9 / 70.8 / 11.5 / −91.3 / 91.3;
  - 40 MHz, 25 °C: 70.4 / 70.2 / 11.4 / −87.8 / 87.8;
  - 70 MHz, full: 67.8 / 67.4 / 10.9 min, −73.2 max, 73.2 min; 25 °C: 70.1 / 69.8 / 11.3 / −81.4 / 81.4;
  - 100 MHz, 25 °C: 69.0 / 68.0 / 11.0 / −76.4 / 76.4.
  SNR excludes the first six harmonics; ENOB = (SINAD − 1.76)/6.02 (p. 8).
- Noise: input-referred noise 0.55 LSB rms at VREF = 0.5 V and 0.28 LSB rms at VREF = 1.0 V, typical, 25 °C
  (Table 1, p. 3). No grounded-input histogram exists in this data sheet.
- Plots (p. 11): Figure 12 (2.5 MHz) SNR in dBFS 71.6 from −30 to −10 dBFS and 71.4 at −3 to −1 dBFS; Figure 14
  (SNR/SFDR against sample rate at 10 MHz) SNR within 0.4 dB from 1 to 80 MSPS (about 70.3–70.6 dBc). Figure 21
  (p. 13), SNR against input frequency at 80 MSPS and 25 °C: 70.9 dBc at 1–10 MHz, 70.4 at 40, 68.9 at 100 MHz.
- DC (Table 1): DNL ±0.40 typ, ±0.65 max LSB; INL ±0.35 typ, ±1.20 max LSB; no missing codes guaranteed; gain drift
  ±12 ppm/°C (±18 with the internal reference).
- Power: 366 mW at 80 MSPS; about 298 mW + 1.09 mW/MSPS read off Figure 32 (p. 16), so 20 MSPS saves only 17 %.
- Data-sheet slips noted: the REFB equation on p. 14 is printed as ½(AVDD + VREF) instead of ½(AVDD − VREF); the
  jitter curves of Figure 31 lie 3 dB below the printed equation.

## AD9235 (DP4), Rev. D, 10/12, 40 pages

- Ordering guide (p. 37): BRU, BRURL7, BRUZ, BRUZRL7 in -20/-40/-65 (28-lead TSSOP) and BCPZ, BCPZRL7 (LFCSP); the
  DP4's AD9235BRU-20 is the listed non-RoHS TSSOP of the 20 MSPS grade.
- Input and clock as the AD9236 (span 1 or 2 V p-p, 7 pF, 3 dB SNR loss on the 1 V span; Tables 1 and 3); minimum
  conversion rate 1 MSPS for every grade (Table 3, p. 4); aperture jitter 0.5 ps rms; the DCS applies to the -65 only
  (Table 3, footnote 1).
- AC (Table 4, p. 5; maximum sample rate, 2 V p-p differential, AIN = −0.5 dBFS, internal 1 V reference), -20 grade:
  SNR 70.8 typ at 2.4 MHz and 25 °C; 70.0 min and 70.4 typ at 9.7 MHz over temperature; 70.6 at 9.7 MHz and 25 °C;
  68.7 at 100 MHz. SINAD 70.6 / 69.9 min / 70.3 / 70.5 / 68.6 at the same points. THD −88.0 at 2.4 MHz. -40 grade:
  SNR 70.6 at 2.4 MHz. -65 grade: SNR 70.5 at 2.4 MHz. Table 4 has no ENOB row.
- Noise: input-referred noise 0.27 LSB rms (2 V span) and 0.54 LSB rms (1 V span), typical, all grades (Table 1,
  p. 3); with the quantization's 1/√12 LSB this gives 71.3 dBFS, matching Table 4's 70.8 dBc at −0.5 dBFS. No
  grounded-input histogram exists.
- Plots: Figure 14 (p. 12), AD9235-20 SNR against sample rate at 10 MHz: differential 70.4–70.5 dBc from 10 to
  20 MSPS, 68.5 at 1 MSPS; Figure 27 (p. 14), SINAD against clock at Nyquist input: -20 grade 70.3–70.5 dBc from 10 to
  20 MSPS, about 67.7 near 1 MSPS. Figure 17: SNR in dBFS 71.2–71.35 from −30 to −1 dBFS.
- DC (Table 1): -20 grade DNL ±0.35 typ, ±0.65 max; INL ±0.45 typ, ±0.80 max LSB; gain drift ±12 ppm/°C.
- Power (Table 1): -20 grade 95 mW typ with a sine input at 20 MSPS.
- Data-sheet slips noted: p. 16 cites Figure 30 for the duty cycle (it is Figure 28); Figure 29's x-axis label;
  Figure 11's values differ from Table 4's at 100 MHz.

## AD9238 (dual, reference only), Rev. D, 6/21, 46 pages

- "Based on the AD9235 converter core" (p. 16). Grades -20/-40/-65, 64-lead LQFP or LFCSP (pp. 45–46).
- AC (Table 2, p. 5; AIN = −0.5 dBFS, DCS enabled): SNR at 2.4 MHz and 25 °C 70.4 / 70.4 / 70.3 dB for -20/-40/-65;
  ENOB 11.5 / 11.5 / 11.4; crosstalk −85 dB.
- Noise: input-referred noise 0.27 LSB rms (2 V span), 0.54 LSB rms (1 V span), all grades (Table 1, p. 4). No
  grounded-input histogram exists.
- Clock: minimum conversion rate 1 MSPS (Table 4, p. 6); aperture jitter 0.5 ps rms.
- Plots: Figures 8–10 (SNR against sample rate) flat within a few tenths of a dB over each grade's range; Figure 23
  (SINAD against clock) 0.6–1.0 dB lower near 1 MSPS.

## Spartan-II, Xilinx DS001 v2.9, 12 March 2021, 99 pages

- Downloaded from AMD's documentation portal,
  `https://docs.amd.com/api/khub/documents/UOAB20VKtExyleq1j4~Z_g/content` (listed as
  `https://docs.amd.com/v/u/en-US/ds001`), SHA-256 40ebad058bb4a47669d10cd6559a37d2457185e2aeb21218b48e0cc781c82b9d.
- Speed grades (p. 5, "Device Ordering Options"): −5 "Standard Performance", −6 "Higher Performance" (commercial
  range only); temperature ranges C = Commercial, 0 to +85 °C, and I = Industrial, −40 to +100 °C, both junction.
- Part marking (p. 5, drawing ds001-1_02_090303, "Sample package with part marking for XC2S50-6PQ208C"): the last
  text line carries the speed ("6") and the operating range ("C"); so "5C" is a −5, commercial part.
- XC2S150 (Table 1, p. 2): 3,888 logic cells, 150,000 system gates, CLB array 24 × 36, 864 CLBs, 260 user I/O at most
  (140 in PQ208), 55,296 bits of distributed RAM, 48K bits of block RAM (12 blocks of 4096 bits, Table 5, p. 11),
  four DLLs. "System performance is supported up to 200 MHz" (p. 2); the DLL's high-frequency mode reaches 180 MHz at
  −5 and 200 MHz at −6 (p. 62).

## Spot checks at source

AD9236 Table 1 (p. 3) and Table 2 (p. 4), and Figures 12 and 14 (p. 11); AD9235 Table 4 (p. 5); AD9238 Table 2
(p. 5); DS001 p. 2 (Table 1) and p. 5 (ordering and marking): all as recorded above.

## Scripts

The readers' helpers, which take every path as an argument: `pdf_pages.py` (locate and render pages),
`render_clip.py`, `render_clips.py` and `render_one_clip.py` (render regions at higher dpi), `plot_paths.py` and
`ad9236_vector_read.py` (read plotted curves from the PDFs' vector paths), `ad9236_trace_stats.py` (statistics of FFT,
INL and DNL traces), `column_runs.py` (pixel runs along columns or rows of a render).

## LTC2145-14 (Red Pitaya), Rev. A, 07/12, 38 pages

Read directly, at the user's request ("compare with this on red pitaya"), from the pages rendered at 160 dpi: p. 4
(Converter Characteristics, Analog Input), p. 5 (Dynamic Accuracy), p. 8 (notes), pp. 9–10 (typical performance)
and p. 37 (revision history, Rev. A of 07/12).

- Red Pitaya's STEMlab 125-14 hardware page names the converter: "ADC: Analog Devices LTC2145-14 Dual 14-bit,
  125 MS/s ADC" (filed as `sources/web_pages/RedPitaya_docs_STEMlab-125-14_hardware_2026-11-28.html`).
- Dynamic Accuracy (p. 5; AIN = −1 dBFS; Note 5, p. 8: 125 Msps, LVDS outputs, differential 2 V p-p encode, 2 V p-p
  input range with differential drive): SNR 73.1 dBFS typ at 5 MHz, 73 typ and 71.4 min over temperature at 70 MHz,
  72.6 typ at 140 MHz; S/(N+D) 73 / 72.8 (70.8 min) / 72.2 dBFS; SFDR 90 dBFS (2nd and 3rd) at 5 MHz.
- Converter Characteristics (p. 4): transition noise 1.25 LSB rms; INL ±1 typ, ±2.6 max LSB; DNL ±0.3 typ, ±0.9 max
  LSB; analog input range 1 to 2 V p-p; sample-and-hold jitter 0.08 ps rms (single-ended encode).
- Shorted-input histogram (p. 9): codes 8184 to 8192 around 8188, consistent with the 1.25 LSB rms.
- SNR against SENSE (p. 10): from about 67 dBFS at 0.6 V to about 73.4 dBFS at 1.3 V, so the 2 V range is the quiet
  one.
- Check: 1.25 LSB of transition noise with the quantization's 1/√12 gives 73.09 dBFS, the 73.1 of p. 5.
