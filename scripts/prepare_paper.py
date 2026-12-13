"""Recalculate the finite channels and prepare template evidence and figures."""

import json
import re
from hashlib import sha256
from pathlib import Path

import yaml
from learner_channel import MODEL, apply, compose, invert, parameters

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs/manuscript"


def numerics():
    d, a = parameters(MODEL.read_text(encoding="utf-8"))
    m = apply(a, d)
    r = invert(d, a)
    k = compose(r, a)
    contraction = k[0][0] - k[0][1]

    def record(x):
        return {
            "numerator": x.numerator,
            "denominator": x.denominator,
            "decimal": float(x),
            "rounded": round(float(x), 4),
        }

    def vector(v):
        return list(map(record, v))

    return {
        "prior": vector(d),
        "prior_percent": [float(100 * x) for x in d],
        "likelihood": list(map(vector, a)),
        "joint": [vector([x * y for x, y in zip(row, d, strict=True)]) for row in a],
        "predictive": vector(m),
        "reverse": list(map(vector, r)),
        "round_trip": list(map(vector, k)),
        "contraction": record(contraction),
    }


def stage():
    settings = yaml.safe_load((DOCS / "config.yaml").read_text(encoding="utf-8"))[
        "paper"
    ]
    cover = settings["cover"]
    figures = [("fig:cover", cover["image"], cover["alt"])]
    for name in settings["frontmatter"]:
        text = (DOCS / name).read_text(encoding="utf-8")
        ((alt, filename, label),) = re.findall(
            r"!\[([^\]]+)\]\((figures/\w+\.png)\)\{#(fig:\w+)\}", text
        )
        figures.append((label, filename, alt))
    expected = ["cover", "channel", "reverse", "composite", "convergence"]
    if [Path(filename).stem for _, filename, _ in figures] != expected:
        raise ValueError("Expected the cover and four channel illustrations in order")
    output = ROOT / "output"
    for name in ("data", "figures"):
        (output / name).mkdir(parents=True, exist_ok=True)
    inputs = [
        MODEL,
        ROOT / "scripts/learner_channel.py",
        ROOT / "scripts/illustrate.py",
    ]
    sources = {
        str(p.relative_to(ROOT)): sha256(p.read_bytes()).hexdigest() for p in inputs
    }
    entries = []
    for label, filename, alt in figures:
        path = DOCS / filename
        data = path.read_bytes()
        if not (
            path.parent == DOCS / "figures"
            and path.suffix == ".png"
            and data.startswith(b"\x89PNG")
        ):
            raise ValueError("Expected a local PNG figure")
        (output / "figures" / path.name).write_bytes(data)
        entries.append(
            {
                "label": label,
                "filename": path.name,
                "alt_text": alt,
                "generated_by": "scripts/illustrate.py",
                "png_sha256": sha256(data).hexdigest(),
                "source_sha256": sources,
            }
        )
    registry = {"schema_version": "learner_channel_figures_v1", "figures": entries}
    for filename, item in [
        ("data/learner_channel.json", numerics()),
        ("figures/figure_registry.json", registry),
    ]:
        (output / filename).write_text(
            json.dumps(item, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )


if __name__ == "__main__":
    stage()
