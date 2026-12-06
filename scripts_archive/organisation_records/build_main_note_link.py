"""Build the one-paragraph insertion that links Own_images_organisation_plan.md from the main note's Section 5.8."""
import json
import sys
import textwrap
from pathlib import Path

note = Path(sys.argv[1]).read_text(encoding="utf-8")
find = ("or 73 % with the real front for wide records below 28 MHz.\n\n**On the MHO900** the same arithmetic")
assert note.count(find) == 1
para = ("**How the own images would be organised.** A fifth note, `Own_images_organisation_plan.md`, sketches how the "
        "images of the four plans would be built: one image per feature on the mainline platform, with the ADC capture "
        "and its equalization, the PCIe DMA and the DDR path taken from the maintainer's own image once it is public, "
        "and the stream formatter, the preview scope, the DAC stage and AUX OUT written once for every image. It fixes "
        "the interfaces between these parts (eight 12-bit samples per 156.25 MHz clock into every feature core, 64-bit "
        "words into the formatter, numbered packets to one parser on the RK3399), shows where the clock domains would "
        "cross, keeps the correction of the analog response in each feature's compensation filter until mainline "
        "equalizes at the full rate, and orders the work so that models, interfaces, cores simulated alone and the "
        "host's parser come first while the images wait for the mainline image.")
wrapped = "\n".join(textwrap.wrap(para, width=117, break_on_hyphens=False, break_long_words=False))
replace = ("or 73 % with the real front for wide records below 28 MHz.\n\n" + wrapped +
           "\n\n**On the MHO900** the same arithmetic")
fix = [{"id": "ORG1", "find": find, "replace": replace,
        "why": "new note Own_images_organisation_plan.md (user: 'sketch out the planned organization of our unique "
               "images for non-scope function'), linked where Section 5.8 introduces the other plan notes"}]
Path(sys.argv[2]).write_text(json.dumps(fix, ensure_ascii=False, indent=1), encoding="utf-8")
print("1 fix")
