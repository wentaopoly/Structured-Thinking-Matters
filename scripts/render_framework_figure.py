"""Render the paper's framework figure.

The figure is intentionally generated from code so the layout remains
reproducible and easy to revise for paper submissions.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Circle


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "paper" / "figures"


COLORS = {
    "ink": "#1F2933",
    "muted": "#64748B",
    "line": "#334155",
    "blue": "#E8F1FB",
    "blue_edge": "#2B6CB0",
    "teal": "#E5F4F2",
    "teal_edge": "#15807A",
    "amber": "#FFF3D8",
    "amber_edge": "#A86403",
    "gray": "#F4F6F8",
    "gray_edge": "#94A3B8",
    "answer": "#F0F7EA",
    "answer_edge": "#3F7D20",
    "lane": "#F8FAFC",
}


def add_box(
    ax,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    body: str = "",
    face: str = "white",
    edge: str = COLORS["line"],
    title_size: float = 9.5,
    body_size: float = 7.5,
    lw: float = 1.1,
):
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.012,rounding_size=0.035",
        linewidth=lw,
        edgecolor=edge,
        facecolor=face,
        zorder=2,
    )
    ax.add_patch(patch)
    if body:
        ax.text(
            x + w / 2,
            y + h * 0.64,
            title,
            ha="center",
            va="center",
            fontsize=title_size,
            fontweight="bold",
            color=COLORS["ink"],
            zorder=3,
        )
        ax.text(
            x + w / 2,
            y + h * 0.33,
            body,
            ha="center",
            va="center",
            fontsize=body_size,
            color=COLORS["muted"],
            linespacing=1.12,
            zorder=3,
        )
    else:
        ax.text(
            x + w / 2,
            y + h / 2,
            title,
            ha="center",
            va="center",
            fontsize=title_size,
            fontweight="bold",
            color=COLORS["ink"],
            linespacing=1.12,
            zorder=3,
        )
    return patch


def add_arrow(
    ax,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    label: str = "",
    rad: float = 0.0,
    style: str = "-|>",
    dashed: bool = False,
    label_x: float | None = None,
    label_y: float | None = None,
):
    arrow = FancyArrowPatch(
        (x1, y1),
        (x2, y2),
        arrowstyle=style,
        mutation_scale=11,
        linewidth=1.15,
        color=COLORS["line"],
        connectionstyle=f"arc3,rad={rad}",
        linestyle=(0, (4, 3)) if dashed else "solid",
        zorder=1,
    )
    ax.add_patch(arrow)
    if label:
        ax.text(
            (x1 + x2) / 2 if label_x is None else label_x,
            (y1 + y2) / 2 + 0.045 if label_y is None else label_y,
            label,
            ha="center",
            va="center",
            fontsize=6.7,
            color=COLORS["muted"],
            bbox={
                "boxstyle": "round,pad=0.08,rounding_size=0.02",
                "facecolor": "white",
                "edgecolor": "none",
                "alpha": 0.9,
            },
            zorder=3,
        )


def draw_cpdag_icon(ax, x: float, y: float, scale: float = 1.0):
    """Small CPDAG glyph inside the intermediate-state box."""
    pts = {
        "A": (x, y + 0.06 * scale),
        "B": (x + 0.12 * scale, y + 0.14 * scale),
        "C": (x + 0.12 * scale, y - 0.04 * scale),
        "D": (x + 0.26 * scale, y + 0.05 * scale),
    }

    def line(a, b, arrow=False, dashed=False):
        p, q = pts[a], pts[b]
        if arrow:
            add_arrow(
                ax,
                p[0],
                p[1],
                q[0],
                q[1],
                style="-|>",
                dashed=dashed,
            )
        else:
            ax.plot(
                [p[0], q[0]],
                [p[1], q[1]],
                color=COLORS["line"],
                linewidth=1.1,
                linestyle=(0, (4, 3)) if dashed else "solid",
                zorder=3,
            )

    line("A", "B", arrow=True)
    line("C", "B", arrow=True)
    line("B", "D", arrow=False, dashed=True)
    for px, py in pts.values():
        ax.add_patch(
            Circle(
                (px, py),
                radius=0.025 * scale,
                facecolor="white",
                edgecolor=COLORS["teal_edge"],
                linewidth=1.1,
                zorder=4,
            )
        )


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
        }
    )

    fig, ax = plt.subplots(figsize=(7.25, 3.9))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    fig.patch.set_facecolor("white")

    # Lane backgrounds.
    ax.add_patch(
        FancyBboxPatch(
            (0.165, 0.49),
            0.755,
            0.405,
            boxstyle="round,pad=0.012,rounding_size=0.025",
            linewidth=0.8,
            edgecolor="#CBD5E1",
            facecolor=COLORS["lane"],
            zorder=0,
        )
    )
    ax.add_patch(
        FancyBboxPatch(
            (0.165, 0.115),
            0.755,
            0.255,
            boxstyle="round,pad=0.012,rounding_size=0.025",
            linewidth=0.8,
            edgecolor="#CBD5E1",
            facecolor="#FBFBFC",
            zorder=0,
        )
    )
    ax.text(
        0.185,
        0.86,
        "Proposed: schema-constrained CPDAG reasoning",
        ha="left",
        va="center",
        fontsize=9,
        fontweight="bold",
        color=COLORS["blue_edge"],
    )
    ax.text(
        0.185,
        0.335,
        "Baseline: same causal instructions, no explicit state",
        ha="left",
        va="center",
        fontsize=8.6,
        fontweight="bold",
        color=COLORS["muted"],
    )

    add_box(
        ax,
        0.025,
        0.48,
        0.115,
        0.20,
        "Input",
        "premise\n+\nhypothesis",
        face="white",
        edge=COLORS["line"],
    )
    add_box(
        ax,
        0.205,
        0.655,
        0.12,
        0.13,
        "Turn 1\nLLM",
        face=COLORS["blue"],
        edge=COLORS["blue_edge"],
        title_size=8.8,
    )
    add_box(
        ax,
        0.385,
        0.63,
        0.155,
        0.18,
        "CausalAnalysis",
        "variables, skeleton\nsep sets, colliders\noriented edges",
        face=COLORS["amber"],
        edge=COLORS["amber_edge"],
        title_size=8.4,
        body_size=6.4,
    )
    cpdag = FancyBboxPatch(
        (0.61, 0.62),
        0.14,
        0.19,
        boxstyle="round,pad=0.012,rounding_size=0.035",
        linewidth=1.1,
        edgecolor=COLORS["teal_edge"],
        facecolor=COLORS["teal"],
        zorder=2,
    )
    ax.add_patch(cpdag)
    ax.text(
        0.68,
        0.748,
        "CPDAG",
        ha="center",
        va="center",
        fontsize=8.8,
        fontweight="bold",
        color=COLORS["ink"],
        zorder=4,
    )
    ax.text(
        0.68,
        0.682,
        "Markov equivalence\nsummary",
        ha="center",
        va="center",
        fontsize=6.8,
        color=COLORS["muted"],
        linespacing=1.1,
        zorder=4,
    )
    ax.text(
        0.68,
        0.635,
        "validated state",
        ha="center",
        va="center",
        fontsize=6.3,
        color=COLORS["teal_edge"],
        zorder=4,
    )
    add_box(
        ax,
        0.815,
        0.655,
        0.12,
        0.13,
        "Turn 2\nLLM",
        face=COLORS["blue"],
        edge=COLORS["blue_edge"],
        title_size=8.8,
    )
    add_box(
        ax,
        0.815,
        0.43,
        0.12,
        0.13,
        "Answer",
        "Yes / No",
        face=COLORS["answer"],
        edge=COLORS["answer_edge"],
        title_size=9,
        body_size=7.2,
    )

    add_arrow(ax, 0.14, 0.58, 0.205, 0.715)
    add_arrow(ax, 0.325, 0.72, 0.385, 0.72)
    add_arrow(ax, 0.54, 0.72, 0.61, 0.72)
    add_arrow(ax, 0.75, 0.72, 0.815, 0.72)
    add_arrow(ax, 0.875, 0.655, 0.875, 0.56)

    add_box(
        ax,
        0.205,
        0.18,
        0.12,
        0.11,
        "LLM",
        "direct answer",
        face=COLORS["gray"],
        edge=COLORS["gray_edge"],
        title_size=8.8,
        body_size=6.8,
    )
    add_box(
        ax,
        0.61,
        0.18,
        0.14,
        0.11,
        "Unstructured",
        "implicit reasoning",
        face=COLORS["gray"],
        edge=COLORS["gray_edge"],
        title_size=8.0,
        body_size=6.5,
    )
    add_box(
        ax,
        0.815,
        0.18,
        0.12,
        0.11,
        "Answer",
        "Yes / No",
        face="white",
        edge=COLORS["gray_edge"],
        title_size=8.8,
        body_size=6.8,
    )
    add_arrow(ax, 0.14, 0.54, 0.205, 0.235, dashed=True)
    add_arrow(ax, 0.325, 0.235, 0.61, 0.235, "single pass", dashed=True)
    add_arrow(ax, 0.75, 0.235, 0.815, 0.235, dashed=True)

    ax.text(
        0.50,
        0.965,
        "Structured Causal Inference Pipeline",
        ha="center",
        va="center",
        fontsize=10.4,
        fontweight="bold",
        color=COLORS["ink"],
    )
    ax.text(
        0.50,
        0.925,
        "The proposed path externalizes PC-style reasoning before the final yes/no decision.",
        ha="center",
        va="center",
        fontsize=6.9,
        color=COLORS["muted"],
    )

    for ext in ("png", "pdf", "svg"):
        fig.savefig(
            OUT_DIR / f"new_framework.{ext}",
            dpi=320,
            bbox_inches="tight",
            pad_inches=0.04,
        )
    plt.close(fig)


if __name__ == "__main__":
    main()
