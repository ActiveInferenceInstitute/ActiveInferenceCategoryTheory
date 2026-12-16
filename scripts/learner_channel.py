"""Exact Bayesian inversion and channel exercises for the learner model."""

import re
from argparse import ArgumentParser
from fractions import Fraction as F
from pathlib import Path

MODEL = Path(__file__).resolve().parents[1] / "gnn" / "learner_perception_model.md"
# Rows are reported readings; columns are actual readings (smooth, noisy).
REPORT_CHANNEL = ((F(3, 4), F(1, 2)), (F(1, 4), F(1, 2)))


def parameters(source):
    """Read only the two literal matrices in this fixture, after GNN validation."""
    block = source.split("## InitialParameterization")[1].split("## Equations")[0]

    def rows(key):
        (payload,) = re.findall(rf"^{key}=\{{([^}}]+)\}}", block, re.MULTILINE)
        if not re.fullmatch(r"[\d\s.,()]+", payload):
            raise ValueError("Expected numeric tuples in the teaching example")
        return tuple(
            tuple(map(F, row.split(",")))
            for row in re.findall(r"\(([^()]+)\)", payload)
        )

    (prior,) = rows("D")
    channel = rows("A")
    for col in (prior, *zip(*channel, strict=True)):
        if len(col) != 2 or any(x < 0 for x in col) or sum(col) != 1:
            raise ValueError("The fixture needs normalized binary distributions")
    if len(channel) != 2 or len(channel[0]) != 2:
        raise ValueError("Expected two states and two observations")
    return prior, channel


def apply(kernel, distribution):
    return tuple(
        sum(p * q for p, q in zip(row, distribution, strict=True)) for row in kernel
    )


def compose(after, before):
    return tuple(
        zip(*(apply(after, col) for col in zip(*before, strict=True)), strict=True)
    )


def invert(prior, channel):
    marginal = apply(channel, prior)
    if not all(marginal):
        raise ValueError(
            "Specify a convention before conditioning on an impossible observation"
        )
    return tuple(
        tuple(prior[s] * channel[o][s] / marginal[o] for o in range(2))
        for s in range(2)
    )


def composite_exercise(prior, reading, report):
    """Reverse the two binary channels directly, in stages, and with a wrong prior."""
    direct = invert(prior, compose(report, reading))
    reading_prior = apply(reading, prior)
    reading_reverse = invert(prior, reading)
    staged = compose(reading_reverse, invert(reading_prior, report))
    wrong = compose(reading_reverse, invert(prior, report))
    return direct, staged, wrong


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--composite", action="store_true", help="reverse a noisy report")
    args = parser.parse_args()

    d, a = parameters(MODEL.read_text(encoding="utf-8"))
    if args.composite:
        direct, staged, wrong = composite_exercise(d, a, REPORT_CHANNEL)
        for name, value in [
            ("Direct composite reverse", direct),
            ("Reverse in stages", staged),
            ("Reverse in stages (wrong prior)", wrong),
        ]:
            print(name, value)
    else:
        reverse = invert(d, a)
        for name, value in [
            ("Prior", d),
            ("Predicted reading", apply(a, d)),
            ("Bayesian inverse", reverse),
            ("Round trip", compose(reverse, a)),
        ]:
            print(name, value)
