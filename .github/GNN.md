# GNN conformance

The conformance check is the `./run.sh gnn` arm of [`../run.sh`](../run.sh), run
in CI as the step `gnn conformance (pinned)` inside the `gate` job of
`.github/workflows/docs.yml`. It reads `.github/gnn-pin.json` — schema
`gnn-importer-pin/v1` — which pins
`ActiveInferenceInstitute/Generalized_Notation_Notation` at `v6.0.0`
(`574a43ed25670d52e1e6c0a8418ab25cb2f47041`, recorded `2026-12-06`).

The check asserts the installed `gnn.__version__` matches the pin's `tag`, then
parses and type-checks the repository's model declaration,
`gnn/learner_perception_model.md`. That file is not named `.gnn.md`, so the pin lists it in
`spec_files`; GNN's shared reader then validates exactly that file:

```sh
python -m gnn.importers check --repo . --require-pointer --typecheck
```

This pointer records the existing bespoke validation, not a claim that a second
canonical model exists.

Provision the parser with `./run.sh setup` before running the arm locally; without
it the arm exits with code 2 instead of reporting a model failure. See
[`../docs/reference/gnn-materials.md`](../docs/reference/gnn-materials.md) for the full description.
