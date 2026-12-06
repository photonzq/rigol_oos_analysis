"""The project's Matplotlib style for data figures: palette, line widths, fonts, and the figure with a notes panel to
the right of (or below) the data box. Imported by the analysis scripts of this folder."""

import matplotlib.pyplot as plt

FONT_SIZE = 8.0

COLORS = {
    "primary": "#385C9E",
    "neutral": "#4D4D4D",
    "warm_accent": "#9E403D",
    "cool_accent": "#477A57",
    "purple_accent": "#6B5B95",
    "teal_accent": "#3F7F82",
    "brown_accent": "#7D5C46",
    "grey_accent": "#6F6F6F",
    "highlight": "#EED671",
    "annotation": "#767676",
    "text": "#272727",
    "axes": "#000000",
    "background": "#FFFFFF",
}

HIGHLIGHT_ALPHA = 0.24

COLOR_CYCLE = [COLORS[k] for k in ("primary", "warm_accent", "cool_accent", "purple_accent", "teal_accent",
                                   "brown_accent", "grey_accent")]

LINEWIDTH = {"primary": 1.5, "secondary": 1.5, "reference": 1.5}

# blue-white-red map for signed data with a meaningful centre (use with TwoSlopeNorm and a labelled colorbar)
MUTED_CLASSIC_COLORS = ["#385C9E", "#7891B8", "#C4CEDD", "#F7F7F4", "#E2C2BC", "#BE7773", "#9E403D"]


def muted_classic_cmap():
    from matplotlib.colors import LinearSegmentedColormap
    return LinearSegmentedColormap.from_list("muted_classic", MUTED_CLASSIC_COLORS, N=256)


def configure_plot_style() -> None:
    plt.rcParams.update({
        "figure.facecolor": COLORS["background"],
        "axes.facecolor": COLORS["background"],
        "axes.edgecolor": COLORS["axes"],
        "axes.labelcolor": COLORS["text"],
        "text.color": COLORS["text"],
        "xtick.color": COLORS["axes"],
        "ytick.color": COLORS["axes"],
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "DejaVu Sans", "sans-serif"],
        "font.size": FONT_SIZE,
        "axes.labelsize": FONT_SIZE,
        "axes.titlesize": FONT_SIZE,
        "xtick.labelsize": FONT_SIZE,
        "ytick.labelsize": FONT_SIZE,
        "legend.fontsize": FONT_SIZE,
        "axes.linewidth": 0.8,
        "axes.prop_cycle": plt.cycler(color=COLOR_CYCLE),
        "axes.spines.top": True,
        "axes.spines.right": True,
        "xtick.top": True,
        "ytick.right": True,
        "xtick.direction": "in",
        "ytick.direction": "in",
        "legend.frameon": False,
        "axes.grid": False,
        "text.usetex": False,
        "mathtext.fontset": "cm",
        "axes.formatter.use_mathtext": True,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "savefig.facecolor": "white",
        "savefig.bbox": "tight",
    })


def create_figure_with_notes(side="right", panel_size=2.0, axes_size=(4.2, 3.24)):
    width, height = axes_size
    if side == "right":
        fig = plt.figure(figsize=(width + panel_size, height), constrained_layout=True)
        ax, notes_ax = fig.subplots(1, 2, width_ratios=[width, panel_size])
    elif side == "bottom":
        fig = plt.figure(figsize=(width, height + panel_size), constrained_layout=True)
        ax, notes_ax = fig.subplots(2, 1, height_ratios=[height, panel_size])
    else:
        raise ValueError("side must be 'right' or 'bottom'")
    notes_ax.axis("off")
    return fig, ax, notes_ax


def add_notes(ax, notes_ax, lines=(), side="right", legend=True, ncol=1):
    style = dict(ha="left", va="top", linespacing=1.5)
    text = "\n".join(lines)
    if not legend:
        return notes_ax.text(0.0, 1.0, text, transform=notes_ax.transAxes, **style)
    leg = notes_ax.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.0, 1.0),
                          borderaxespad=0.0, borderpad=0.0, ncol=ncol)
    if not text:
        return leg
    offset, anchor = ((0, -10), (0.0, 0.0)) if side == "right" else ((14, 0), (1.0, 1.0))
    return notes_ax.annotate(text, xy=anchor, xycoords=leg, xytext=offset, textcoords="offset points", **style)
