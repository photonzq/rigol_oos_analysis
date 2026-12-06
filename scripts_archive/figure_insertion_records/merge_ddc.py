import json
from pathlib import Path

sp = Path(__file__).parent
cites = json.loads((sp / "cites_ddc.json").read_text(encoding="utf-8"))
hires = json.loads((sp / "ins_ddc_hires.json").read_text(encoding="utf-8"))
flows = json.loads((sp / "flowjson" / "ddc.json").read_text(encoding="utf-8"))
SCRIPT = " Script: `scripts_archive/flow_ddc.py`."


def set_caption(key, text):
    for it in flows:
        if it["key"] == key:
            it["caption"] = text + SCRIPT
            return
    raise SystemExit(f"no item {key}")


def append_caption(key, sentence):
    for it in flows:
        if it["key"] == key:
            assert it["caption"].endswith(SCRIPT), key
            it["caption"] = it["caption"][: -len(SCRIPT)] + " " + sentence + SCRIPT
            return
    raise SystemExit(f"no item {key}")


set_caption("ddc_droop_downstream",
            "Handing the droop on (Section 6.3): after the decimating filter the correction of Eq. (20), 2.9 dB at "
            "the band edge, moves to where the data go next: a lock-in needs none, a receiver's software corrects "
            "with a fixed curve, and the spectrum analyser adds a fixed dB offset per column in its level stage "
            "(`RTSA_implementation_plan.md`, Section 3).")
set_caption("ddc_mho900_dac",
            "The MHO900's two-channel generator (Section 9): $I$ and $Q$, or $X$ and $Y$, leave as two analog "
            "signals at 1 GSa/s and 100 MHz. The DAC38J82 takes its data over JESD204B, so an own image needs a "
            "JESD204B transmitter for whatever it sends to the DAC, the DDC outputs as well as a stream from the "
            "host (main note Section 5.9); LiteJESD204B is one candidate.")
append_caption("ddc_lockin_image",
               "The preview's records are drawn going straight to the DMA; the plan says only that the host reads "
               "a record through the image's DMA as one more kind of packet.")
append_caption("ddc_playback_ring",
               "The plan does not say where the ring sits in the chain; the figure puts it between the DMA and the "
               "stream entry.")

# the plan's sentence said that only a stream from the host needs the JESD204B transmitter; the main note's
# Section 5.9 states that the DAC38J82 takes its data over JESD204B, so any own image needs one
fix = [{"cite": [[
    "two analog signals; a stream from the host to it needs a JESD204B transmitter for its DAC38J82 (main note Section 5.9).",
    "two analog signals. The DAC38J82 takes its data over JESD204B, so the own image needs a JESD204B transmitter for\r\n"
    "them, as for a stream from the host (main note Section 5.9).",
]]}]
# the block diagram is cited where it stands, at the end of Section 2, instead of in the introduction (the new
# diagrams of Section 2 come before it)
cites = [c for c in cites if "so they can run at the same time" not in c["cite"][0][0]]
fix += [
    {"cite": [["Lower rates come from further decimation on the RK3399, where the samples are few.",
               "Lower rates come from further decimation on the RK3399, where the samples are few.\r\n"
               "Figure 1 shows the receiver, the digitizer of Section 3 and their output paths."]]},
    # a forward pointer in the paths table would cite the USB figure before the diagrams of Section 4
    {"cite": [["estimate (Eqs. 11–12, Figure 4)", "estimate (Eqs. 11–12)"]]},
]
# diagrams that the text cites after an existing figure go after that figure's caption
REANCHOR = {
    "ddc_anti_alias": "*Figure 2. (a) Noise-limited SNR of a full-scale sine and the ENOB of Eq. (7)",
    "ddc_point_s4": "*Figure 6. LUT and DSP shares of the design points as counted (open circles)",
    "ddc_lockin_image": "*Figure 7. LUTs and block RAM of each feature's image of its own",
    "ddc_hires_image": "*Figure 7. LUTs and block RAM of each feature's image of its own",
    "ddc_receiver_image": "*Figure 7. LUTs and block RAM of each feature's image of its own",
    "ddc_ddc_hires_image": "*Figure 7. LUTs and block RAM of each feature's image of its own",
    "ddc_nb_duc": "packet back into the card-to-host stream.",
    "ddc_lockin_h_stream": "*Figure 10. LUTs and block RAM of lock-in and DDC-receiver images",
    "ddc_transceiver": "*Figure 10. LUTs and block RAM of lock-in and DDC-receiver images",
    "ddc_bram_states": "*Figure 12. Frequencies per back end against the window that holds the LOs",
    "ddc_software_demod": "*Figure 12. Frequencies per back end against the window that holds the LOs",
}
for it in flows:
    if it["key"] in REANCHOR:
        it["anchor"] = REANCHOR[it["key"]]
merged = cites + fix + hires + flows
(sp / "ddc_merged.json").write_text(json.dumps(merged, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(merged), "items")
