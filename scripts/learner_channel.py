"""Exact channel, Bayesian inverse and posterior sampler for the teaching model."""

import re
from fractions import Fraction as F
from pathlib import Path

MODEL = Path(__file__).resolve().parents[1] / "gnn" / "learner_perception_model.md"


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


if __name__ == "__main__":
    d, a = parameters(MODEL.read_text(encoding="utf-8"))
    reverse = invert(d, a)
    for name, value in [
        ("Prior", d),
        ("Predicted reading", apply(a, d)),
        ("Bayesian inverse", reverse),
        ("Round trip", compose(reverse, a)),
    ]:
        print(name, value)
