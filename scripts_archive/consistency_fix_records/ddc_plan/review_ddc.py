"""Reviewed version of the DDC-plan fix list: two wording changes and one moved sentence."""
import json
from pathlib import Path

sp = Path(__file__).parent
fixes = json.loads((sp / "fixjson" / "ddc.json").read_text(encoding="utf-8"))
out = []
for fx in fixes:
    fx = dict(fx)
    # the wideband DDC has a CIC (the polyphase one by 8); what it lacks is the second CIC with the rate change R_CIC
    for key in ("replace",):
        fx[key] = fx[key].replace("it has no CIC with a rate change $R_\\text{CIC}$",
                                  "it has no second CIC with a rate change $R_\\text{CIC}$")
        fx[key] = fx[key].replace("The wideband DDC has no CIC with a rate change $R_\\text{CIC}$:",
                                  "The wideband DDC has no second CIC with a rate change $R_\\text{CIC}$:")
    # the software sentence goes after the bandwidth sentence, which belongs to the rates before it
    if "In software the front port needs no protocol of its own" in fx["replace"]:
        fx["find"] = ("In bandwidth: about 2.3 MHz of complex band per DDC over Ethernet, and about 8 MHz over USB at "
                      "40 MB/s.")
        fx["replace"] = (
            "In bandwidth: about 2.3 MHz of complex band per DDC over Ethernet, and about 8 MHz over USB at 40 MB/s.\n"
            "In software the front port needs no protocol of its own: the adapter and a Wi-Fi stick are network\n"
            "interfaces, which the TCP server described below serves as it serves the built-in Ethernet, and for a USB\n"
            "stick a thread on the RK3399 takes complete packets from the RAM ring and writes them to a file, which the\n"
            "computer's parser reads later.")
    out.append(fx)
n_second = sum("no second CIC" in fx["replace"] for fx in out)
assert n_second == 2, n_second
(sp / "fixjson" / "ddc_reviewed.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(out), "fixes")
