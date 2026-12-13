# Mapping Category Theory Concepts onto a Finite Active Inference Teaching Model

**Daniel Ari Friedman**

Active Inference Institute

## Visual exercise

Start with the [joint distribution](figures/cover.png). Trace the masses leaving each state and arriving at each reading. Then work through the graphical abstracts in order.

- [Forward channel](front_forward.md)
- [Reverse channel](front_reverse.md)
- [Composition](front_composite.md)
- [Convergence](front_iteration.md)

The [exact calculator](../../scripts/learner_channel.py) uses fractions from the [teaching model](../../gnn/learner_perception_model.md). The [plot generator](../../scripts/illustrate.py) uses those same fractions. Recreate the figures with the pinned template environment. The comparison mode is byte exact and requires the same rasterizer and fonts. The mathematical tests run separately under the standard library.

```sh
python3 scripts/learner_channel.py
./run.sh tests
"$renderer_checkout/.venv/bin/python" scripts/illustrate.py --check
```

Remove the last flag to regenerate the images after a reviewed change. Rebuilding the illustrations does not alter either study action.

## Source

- [Abstract](00_abstract.md)
- [Curriculum and model](01_design.md)
- [Worked inference](02_worked_update.md)
- [Evidence and scope of the exercise](03_validation.md)
- [References](99_references.md)

The [render configuration](config.yaml) enables PDF and HTML. The [bibliography](references.bib) records the sources cited in the text. The [preamble](preamble.md) supplies PDF typesetting.

## Render and validate

Use a clean checkout of this repository and a separate checkout of the
[pinned docxology template](https://github.com/docxology/template/tree/87704feae0a4490ef7dad9c931d268e8c30273c2).
Install Git, uv, the Node.js release specified by the template with npm, Pandoc, pandoc-crossref, XeLaTeX, BibTeX, and the dependencies in the
[template setup guide](https://github.com/docxology/template/blob/87704feae0a4490ef7dad9c931d268e8c30273c2/docs/guides/startup-and-setup.md).
Run from the source checkout root.

```bash
source_checkout="$(pwd -P)"
slug="$(basename "$source_checkout")"
renderer_checkout="$(mktemp -d)/template"
git clone --filter=blob:none --no-checkout https://github.com/docxology/template.git "$renderer_checkout"
git -C "$renderer_checkout" sparse-checkout set infrastructure scripts projects
git -C "$renderer_checkout" checkout --detach 87704feae0a4490ef7dad9c931d268e8c30273c2
cd "$renderer_checkout"
uv sync --locked
npm ci --ignore-scripts --no-audit --no-fund
"$renderer_checkout/.venv/bin/python" "$source_checkout/scripts/prepare_paper.py"
mkdir -p projects/working
ln -s "$source_checkout" "projects/working/$slug"
uv run --no-sync python scripts/pipeline/stage_03_render.py --project "working/$slug"
uv run --no-sync python scripts/pipeline/stage_04_validate.py --project "working/$slug"
```

The [preparation step](../../scripts/prepare_paper.py) places five tracked illustrations and their source hashes in the template output tree. It independently reconstructs the numeric evidence in `output/data/learner_channel.json`. Inspect the fractions and rounded values there before comparing the prose.

Check `output/pdf/` and `output/web/` in the source checkout for the assembled
paper. The validation verdict and provenance are recorded in `output/reports/`.

To verify a finished PDF, run the command below from the source root with the same renderer interpreter. It checks that the validation report passed, compares the decoded pixels on each page with its intended source, and verifies the corresponding web resources.

```sh
"$renderer_checkout/.venv/bin/python" scripts/verify_paper.py
```
