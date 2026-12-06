"""One-off: add the two new prefilter diagrams of Section 12 to flow_mca.py, only if its SHA-256 starts with the given
prefix: the functions pf_reset_switch and pf_precision_clamp (copied from pf56_trial.py, below its marker line) before
"DIAGRAMS = {", their registry rows after the transformer's, and the docstring's list of the prefilter's designs.
Keeps the file's line endings; writes to <out> (flow_mca.py itself to apply).

Usage: python apply_flow_pf56.py <flow_mca.py> <pf56_trial.py> <sha prefix> <out>
"""
import hashlib
import sys
from pathlib import Path

flow, trial, prefix, out = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
raw = flow.read_bytes()
sha = hashlib.sha256(raw).hexdigest()
if not sha.startswith(prefix):
    raise SystemExit(f"flow_mca.py changed: {sha[:12]}, expected {prefix}; nothing written")
text = raw.decode("utf-8")
crlf = "\r\n" in text
text = text.replace("\r\n", "\n")
funcs = trial.read_text(encoding="utf-8").replace("\r\n", "\n").split("# MARKER\n", 1)[1]
funcs = funcs.split('\nif __name__ == "__main__":', 1)[0].rstrip("\n") + "\n\n\n"


def swap(t, old, new):
    assert t.count(old) == 1, (old[:60], t.count(old))
    return t.replace(old, new)


text = swap(text, "DIAGRAMS = {\n", funcs + "DIAGRAMS = {\n")
text = swap(text, '    "mca_pf_transformer": pf_transformer,\n',
            '    "mca_pf_transformer": pf_transformer,\n    "mca_pf_reset_switch": pf_reset_switch,\n'
            '    "mca_pf_precision_clamp": pf_precision_clamp,\n')
old_doc = ("passive network on the BNC, chosen; a board with gain, open; a DC-coupled servo, limited; a transformer,\n"
           "rejected) and the one-channel XRF image")
new_doc = ("passive network on the BNC, chosen; a board with gain, open; a DC-coupled servo, limited; a transformer,\n"
           "rejected; a switch that restores the node after each reset, open; an op-amp precision clamp, limited) and\n"
           "the one-channel XRF image")
text = swap(text, old_doc, new_doc)
for ln in new_doc.split("\n"):
    assert len(ln) <= 117, ln
if crlf:
    text = text.replace("\n", "\r\n")
out.write_bytes(text.encode("utf-8"))
print("written", out, "sha", hashlib.sha256(out.read_bytes()).hexdigest()[:12])
