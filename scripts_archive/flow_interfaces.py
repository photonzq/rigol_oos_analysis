"""Named interfaces between the blocks of the own FPGA images, for the arrow labels of the flow diagrams.

Each interface is written once here, with the word format on the label's first line and the rate on its second, so
that every figure that draws the same connection says the same thing. Each entry names where the numbers come from
(the note and section); a value the notes leave open is written as such and is not filled in. The organisation sketch,
Own_images_organisation_plan.md, uses these labels first; the other notes' diagrams can take them over.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Interface:
    words: str          # first label line: word format
    rate: str = ""      # second label line: rate or clock
    kind: str = "data"  # line style: data or control
    source: str = ""    # where the numbers are stated (not drawn)

    def label(self):
        return f"{self.words}\n{self.rate}" if self.rate else self.words


# ADC to fabric: 15 Gb/s over 28 LVDS lanes, 536 Mb/s if spread over all of them or 625 Mb/s if four lanes carry
# framing; which of the two holds is not known (main note, Section 5.3).
LANES = Interface("28 lanes", "536–625 Mb/s", source="main note 5.3")

# Sample stream after the capture: eight samples per 156.25 MHz clock in every channel mode, i.e. 8/m samples per
# channel with m = 1, 2 or 4 channels (DDC plan Section 2; tagging plan Section 2; main note 5.3).
SAMPLES = Interface("8 × 12 bit", "156.25 MHz", source="DDC plan 2; tagging plan 2")

# Words from a feature core into the stream formatter, and the formatter's packets: the plans size every FIFO on this
# path in 64-bit words (DDC plan 6.1: 512 × 64-bit output FIFO; tagging plan 4: 64-bit tags, 1,024 × 64-bit elastic
# FIFO; lock-in plan 6: 512 × 64-bit output FIFO; RTSA plan 3: snapshot read out from 96 to 64 bits).
WORDS = Interface("64-bit words", "per packet", source="DDC 6.1, tagging 4, lock-in 6, RTSA 3")
PACKETS = Interface("packets of", "64-bit words", source="DDC plan 4 and 6.1")

# PCIe into the RK3399's RAM, as measured with the maintainer's test images (main note 5.3 and 6.3).
PCIE_X4 = Interface("Gen2 ×4", "752 MiB/s", source="main note 5.3, 6.3 (measured)")
PCIE_X2 = Interface("Gen2 ×2", "575 MiB/s", source="main note 5.3, 6.3 (measured)")

# DDR paths: the DHO900's processing-system pair through the AXI HP ports, written at 2.5 GB/s by the maintainer's
# image (512 MiB); the acquisition chip behind a x16 fabric controller, 2 x 600 MHz x 2 B = 2.4 GB/s peak, 256 MiB
# reachable for certain (DDC plan Section 4; main note 6.1).
AXI_HP = Interface("AXI HP", "2.5 GB/s", source="DDC plan 4; main note 6.1, 6.3")
X16 = Interface("×16 DDR3", "2.4 GB/s peak", source="DDC plan 4")

# Analog outputs: the AD9744 takes 14-bit samples at 156.25 MSa/s, one per clock (main note 5.5; DDC plan 4);
# AUX OUT is one FPGA output driven by a second-order sigma-delta modulator at 156.25 MHz (DDC plan 4).
DAC = Interface("14 bit", "156.25 MSa/s", source="main note 5.5; DDC plan 4")
AUX = Interface("1 bit, Σ–Δ", "156.25 MHz", source="DDC plan 4")

# Outputs of a feature towards the DAC stage, each at the rate of its own chain (DDC plan 4 and 6.7).
FEATURE_OUT = Interface("outputs at", "their own rate", source="DDC plan 4, 6.7")

# Host-to-card stream into the DAC: 64-bit words through a 4,096 x 64-bit clock-crossing FIFO (DDC plan 6.7).
H2C = Interface("64-bit words", "host to card", source="DDC plan 6.7")

# Host registers: 32-bit registers with read-back (lock-in plan 6: 24 x 32 bit; DDC plan 6.7: 8 x 32 bit;
# tagging plan 6.1: 16 host registers in the merger). The register bus itself is not stated in any note.
REGS = Interface("32-bit", "registers", kind="control", source="lock-in 6, DDC 6.7, tagging 6.1")

# Feature outputs as the plans state them.
IQ = Interface("I/Q words", "≤ 4.88 MSa/s", source="DDC plan 2 (narrowband)")
TAGS = Interface("64-bit tags", "≤ 156 M/s", source="tagging plan 2 and 4")
