"""Reproduce all five introductory graphics with the template's plotting runtime."""

import argparse
from fractions import Fraction as F
from io import BytesIO
from pathlib import Path

import matplotlib as mpl
from learner_channel import MODEL, apply, compose, invert, parameters
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path as PlotPath

ROOT = Path(__file__).resolve().parents[1]
INK = "#15243b"
TEAL = "#096b63"
CORAL = "#ac4228"
GOLD = "#ffc56c"
MINT = "#64e2c1"
GREY = "#405368"
PAPER = "#f3f6f6"
WHITE = "#ffffff"
mpl.rcParams.update({"font.family": "DejaVu Sans", "text.usetex": False})


def page(title, section, cover=False):
    fig = Figure(figsize=(8, 8), dpi=220, facecolor=INK if cover else PAPER)
    FigureCanvasAgg(fig)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, 100)
    ax.set_ylim(100, 0)
    ax.axis("off")
    ax.add_patch(Rectangle((0, 0), 100, 19, facecolor=INK))
    text(ax, 5, 5, "FINITE CHANNELS     /     " + section, 13, MINT, True)
    text(ax, 5, 12.4, title, 22, WHITE, True)
    return ax


def text(ax, x, y, s, size=15, color=INK, bold=False, align="left"):
    ax.text(
        x,
        y,
        s,
        fontsize=size,
        color=color,
        weight="bold" if bold else "normal",
        ha=align,
        va="center",
    )


def save(ax, name, check):
    data = BytesIO()
    ax.figure.savefig(data, format="png", metadata={"Software": "Learner channel"})
    path = ROOT / "docs" / "manuscript" / "figures" / (name + ".png")
    if check:
        if data.getvalue() != path.read_bytes():
            raise ValueError(
                "Raster differs from the reference. Check data, script, fonts and renderer version."
            )
    else:
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(data.getvalue())


def matrix(ax, m, rows, cols, value):
    for j, col in enumerate(cols):
        text(ax, 45 + 32 * j, 26, col, 15, GREY, True, "center")
    for i, row in enumerate(rows):
        text(ax, 5, 42 + 22 * i, row, 15, INK, True)
        for j, v in enumerate(m[i]):
            x, y = 30 + 32 * j, 32 + 22 * i
            color = TEAL if i == 0 else CORAL
            ax.add_patch(Rectangle((x, y), 30, 20, facecolor=WHITE))
            ax.add_patch(Rectangle((x, y + 18), float(v) * 30, 2, facecolor=color))
            text(ax, x + 15, y + 9, value(v), 21, color, True, "center")


def generate(check):
    prior, A = parameters(MODEL.read_text(encoding="utf-8"))
    m = apply(A, prior)
    R = invert(prior, A)
    K = compose(R, A)
    gap = K[0][0] - K[0][1]
    ax = page("One joint distribution, two directions", "BAYESIAN INVERSION", True)
    text(ax, 5, 23, "STATE", 13, WHITE, True)
    text(ax, 95, 23, "READING", 13, WHITE, True, "right")
    # The ribbon thickness is the joint mass in a 50-unit total.
    start = [29, 38 + 50 * float(prior[0])]
    end = [29, 38 + 50 * float(m[0])]
    for s in range(2):
        for o in range(2):
            y, z = start[s], end[o]
            w = float(prior[s] * A[o][s]) * 50
            path = PlotPath(
                [
                    (21, y),
                    (50, y),
                    (50, z),
                    (79, z),
                    (79, z + w),
                    (50, z + w),
                    (50, y + w),
                    (21, y + w),
                    (21, y),
                ],
                [1, 4, 4, 4, 2, 4, 4, 4, 79],
            )
            ax.add_patch(
                PathPatch(
                    path, facecolor=[MINT, GOLD][s], alpha=0.8, edgecolor=INK, lw=1
                )
            )
            start[s] += w
            end[o] += w
    for i, (state, reading) in enumerate(
        zip(["Rooted", "Floating"], ["Smooth", "Noise"], strict=True)
    ):
        y = start[i] - 25 * float(prior[i])
        z = end[i] - 25 * float(m[i])
        text(ax, 4, y - 2, state, 14, WHITE)
        text(ax, 4, y + 3, f"{float(prior[i]):.0%}", 17, [MINT, GOLD][i], True)
        text(ax, 96, z - 2, reading, 14, WHITE, align="right")
        text(ax, 96, z + 3, f"{float(m[i]):.0%}", 17, WHITE, True, "right")
    text(
        ax,
        5,
        95,
        "Each ribbon carries the probability of one state and reading.",
        14,
        WHITE,
    )
    save(ax, "cover", check)
    ax = page("Predict the reading from the state", "01    FORWARD")
    matrix(
        ax, A, ["Smooth", "Noise"], ["Rooted", "Floating"], lambda v: f"{float(v):.2f}"
    )
    text(ax, 5, 85, "Each state column sums to one.", 17, TEAL, True)
    text(
        ax, 5, 93, "Weight the columns by the prior to predict each reading.", 14, GREY
    )
    save(ax, "channel", check)
    ax = page("Condition on the reading", "02    REVERSE")
    matrix(ax, R, ["Rooted", "Floating"], ["Smooth", "Noise"], str)
    text(ax, 5, 85, "Each reading now selects a state distribution.", 17, TEAL, True)
    text(
        ax,
        5,
        93,
        "The reverse channel depends on the prior used to build it.",
        14,
        GREY,
    )
    save(ax, "reverse", check)
    ax = page("Draw a reading, then a new state", "03    COMPOSITION")
    matrix(ax, K, ["Rooted", "Floating"], ["From rooted", "From floating"], str)
    text(ax, 5, 85, "Returning to the same state is uncertain.", 17, TEAL, True)
    text(ax, 5, 93, "The two off-diagonal probabilities are both positive.", 14, GREY)
    save(ax, "composite", check)
    ax = page("The prior is a fixed point", "04    ITERATION")
    for val in range(0, 101, 20):
        ax.plot([13, 92], [78 - 0.5 * val] * 2, color="#c8d2d7", lw=1)
        text(ax, 10, 78 - 0.5 * val, f"{val}%", 12, GREY, align="right")
    for x in (F(1), F(0)):
        seq = [x]
        for _ in range(6):
            seq.append(apply(K, (seq[-1], 1 - seq[-1]))[0])
        ax.plot(
            [13 + 13 * i for i in range(7)],
            [78 - 50 * float(v) for v in seq],
            "-o",
            color=TEAL if x else CORAL,
            lw=3,
            ms=7,
        )
    for i in range(7):
        text(ax, 13 + 13 * i, 82, i, 13, GREY, align="center")
    text(ax, 5, 23, "Probability of rooted", 14, INK, True)
    text(ax, 93, 54, f"{float(prior[0]):.0%} fixed point", 14, TEAL, True, "right")
    text(ax, 5, 91, "Applications of the same round-trip channel", 16, INK, True)
    text(ax, 5, 96, f"Each step multiplies the signed deviation by {gap}.", 14, GREY)
    save(ax, "convergence", check)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    generate(parser.parse_args().check)
