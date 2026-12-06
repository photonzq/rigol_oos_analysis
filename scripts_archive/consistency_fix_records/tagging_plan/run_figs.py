import json
import py_compile
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from figs_a import FIGS  # noqa: E402
from figs_b import FIGS_B  # noqa: E402

ROOT = Path(r"<notes folder>")
copies = {}
out = []
for key, script, func, old, end, new, why in FIGS + FIGS_B:
    src = copies.get(script) or (ROOT / script).read_bytes().decode("utf-8")
    if "\r\n" in src:  # the script has CRLF line endings: give old and new the same
        old, new = old.replace("\n", "\r\n"), new.replace("\n", "\r\n")
        end = end.replace("\n", "\r\n") if end else end
        why += " The script has CRLF line endings, so old and new are given with CRLF."
    if end is not None:  # old = from the start marker through the end marker
        i = src.index(old)
        j = src.index(end, i) + len(end)
        old = src[i:j]
    n = src.count(old)
    print(f"{key} / {func}: old occurs {n} time(s)")
    if n != 1:
        continue
    src = src.replace(old, new)
    copies[script] = src
    out.append({"key": key, "script": script, "function": func, "old": old, "new": new, "why": why})
cdir = HERE / "script_copies"
cdir.mkdir(exist_ok=True)
for script, src in copies.items():
    p = cdir / Path(script).name
    p.write_bytes(src.encode("utf-8"))
    py_compile.compile(str(p), cfile=str(cdir / (p.stem + ".pyc")), doraise=True)  # syntax only; nothing is run
    long = [ln for ln in src.split("\n") if len(ln) > 120]
    print(p.name, "compiles; lines over 120:", len(long))
(HERE / "tagging_figures.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("entries:", len(out))
