TBD = "scripts_archive/tt_block_diagram.py"
FT = "scripts_archive/flow_tagging.py"

TBD_NEW_BODY = '''    adc = box(ax, xs[0], y, w, h, "ADC capture,\\ncore offsets,\\n8 samples per\\n6.4 ns clock", c_main)
    cond = box(ax, xs[1], y, w, h, "Optional CFD\\non all eight\\nsamples", c_main)
    det = box(ax, xs[2], y, w, h, "Crossing\\ndetection,\\nfour lanes", c_main)
    itp = box(ax, xs[3], y, w, h, "Four\\ninterpolators,\\nbias tables,\\ntags, FIFOs", c_main)
    tag = box(ax, xs[4], y, w, h, "Merger, elastic\\nFIFO, overflow\\nmarks,\\nAUX OUT pulse", c_main)
    dma = box(ax, xs[5], y, 15.0, h, "PCIe DMA\\nto the RK3399", c_main)
    for a, b in ((adc, cond), (cond, det), (det, itp), (itp, tag), (tag, dma)):
        arrow(ax, right(a), left(b), c_main)

    scope = box(ax, xs[0], 42.0, 79.0, 9.0,
                "Scope's own blocks in this image (preview P3): trigger, DDR3 record, read path;\\n"
                "the normal display, triggered on the same edges, with the scope's usual dead time", c_prev)
    arrow(ax, top(adc), (top(adc)[0], 41.8), c_prev)
    arrow(ax, right(scope), top(dma), c_prev)

    yb, hb = 2.0, 11.0
    dl = box(ax, xs[1], yb, w, hb, "Delay lines\\nof the raw\\nsamples, one\\nper preview", c_prev)
    snip = box(ax, xs[2], yb, w, hb, "Snippets of\\nselected events\\n(preview P1)", c_prev)
    emap = box(ax, xs[3], yb, w, hb, "Edge map in\\nequivalent time\\n(preview P2)", c_prev)
    hist = box(ax, xs[4], yb, w, hb, "Histograms:\\nstart–stop, $g^{(2)}$;\\nrate counters", c_hist)
    host = box(ax, xs[5], yb, 15.0, hb, "RK3399: RAM\\nring buffer,\\nfiles, network", c_host)
    # raw samples, tapped at the ADC capture before the optional CFD, into both delay lines
    xa = bottom(adc)[0]
    ax.add_line(Line2D([xa, xa], [bottom(adc)[1], left(dl)[1]], color=c_prev, linewidth=1.0))
    arrow(ax, (xa, left(dl)[1]), left(dl), c_prev)
    arrow(ax, right(dl), left(snip), c_prev)  # the snippets' delay line
    y2, xe = 0.3, emap[0] + 3.0  # the edge map's delay line, routed under the snippets
    ax.add_line(Line2D([bottom(dl)[0], bottom(dl)[0], xe], [bottom(dl)[1], y2, y2], color=c_prev, linewidth=1.0))
    arrow(ax, (xe, y2), (xe, bottom(emap)[1]), c_prev)
    arrow(ax, bottom(det), top(snip), c_prev)  # selected events
    # P1 takes a copy of the event's tag from the interpolators and sets the snippet bit in it
    xp, xi, yt = snip[0] + 0.85 * snip[2], itp[0] + 0.2 * itp[2], 18.0
    ax.add_line(Line2D([xp, xi], [yt, yt], color=c_prev, linewidth=1.0))
    arrow(ax, (xp, yt), (xp, top(snip)[1]), c_prev)
    arrow(ax, (xi, yt), (xi, bottom(itp)[1]), c_prev)
    arrow(ax, bottom(itp), top(emap), c_prev)
    arrow(ax, bottom(tag), top(hist), c_hist)
    arrow(ax, bottom(dma), top(host), c_host)

    ybus = -1.4
    for b in (snip, emap, hist):
        x0 = b[0] + b[2] / 2
        ax.add_line(Line2D([x0, x0], [b[1] - 0.2, ybus], color=c_host, linewidth=1.0, linestyle=(0, (4, 2))))
    xh = host[0] + host[2] / 2
    ax.add_line(Line2D([snip[0] + snip[2] / 2, xh], [ybus, ybus], color=c_host, linewidth=1.0,
                       linestyle=(0, (4, 2))))
    arrow(ax, (xh, ybus), (xh, host[1] - 0.2), c_host, dashed=True)
    ax.text((emap[0] + hist[0] + hist[2]) / 2, ybus - 0.8, "read by the host through the DMA", ha="center",
            va="top", fontsize=FONT_SIZE, color=COLORS["text"])
'''

# (key, script, function, old_start_marker, old_end_marker or None for a literal old, new, why)
FIGS = [
 ("tt_block_diagram (Figure 6)", TBD, "module docstring",
  """Middle row: the tagging path, which sees every sample. Top: the scope part kept in the same image (preview P3).
Bottom row: the delay line and snippet capture (P1), the equivalent-time edge map (P2), the histogram units with the
AUX OUT pulse, and the host. Solid arrows carry samples or tags; the dashed line is read by the host through the DMA.""",
  None,
  """Middle row: the tagging path, which sees every sample; the merger also drives the AUX OUT pulse. Top: the scope's own
blocks kept in the same image (preview P3). Bottom row: the delay lines of the raw samples, tapped before the optional
CFD, one for the snippet capture (P1) and one for the equivalent-time edge map (P2); the histogram units; and the
host. P1 takes a copy of each selected event's tag from the interpolators and sets the snippet bit in it. Solid arrows
carry samples or tags; the dashed line is read by the host through the DMA.""",
  "Docstring follows the drawing below (items 1, 3, 4, 5)."),
 ("tt_block_diagram (Figure 6)", TBD, "main",
  '    adc = box(ax, xs[0], y, w, h, "ADC capture,',
  '            va="top", fontsize=FONT_SIZE, color=COLORS["text"])\n',
  TBD_NEW_BODY,
  "Item 1: 'AUX OUT pulse' moves from the histogram box (now 'rate counters', which that block counts) to the merger "
  "box, which also names the elastic FIFO. Item 3: the single 'Delay line of the sample stream' fed from the CFD's "
  "bottom becomes 'Delay lines of the raw samples, one per preview', fed from the ADC capture before the CFD (elbow "
  "down the empty first column); it feeds P1 directly and P2 by a line under the snippets box, and the old "
  "snippets-to-edge-map arrow is removed, so no samples pass through P1. Item 4: P1 keeps its input from the "
  "detection and gains a two-headed elbow to the interpolators (tag copy down, snippet bit up); the interpolator box "
  "names 'tags, FIFOs' because the time assembly and lane FIFOs are interpolator items in tt_budget.py, and the "
  "merger box keeps the merger's items. Item 5: the top box shows only trigger, DDR3 record and read path, i.e. the "
  "scope's own blocks. Geometry (data units): connector at y = 18 from x = 46.2 to 53.5 crosses neither det->P1 "
  "(x = 41.15) nor itp->P2 (x = 57.85); P2's delay line runs at y = 0.3 and enters P2 at x = 53.6, left of P2's "
  "read drop at 57.85; the read bus moves from y = -0.6 to -1.4 to make room, so the one crossing left is P2's "
  "delay line over the dashed read drop of P1. Box lines were kept within the widest existing line ('AUX OUT pulse', "
  "about 0.79 in); not rendered, so check the image when it is redrawn."),
]
