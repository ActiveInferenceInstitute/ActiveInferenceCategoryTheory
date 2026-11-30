# GNN materials for the syllabus

[Generalized Notation Notation](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation)
(GNN) is a plain-text notation for Active Inference generative models: a
specification declares its variables and dimensions, what connects to what, the
parameters, and the equations, in named sections a program can read.

These files support the *Map the model* activity in the
[Connections unit](../IntroAdventureSyllabus.md#connections):

- **[map_the_model.template.md](map_the_model.template.md)** — the exercise: how
  to read a specification, a starting correspondence between category-theoretic
  notions and GNN sections, a hand-worked perception update, and how to run your
  own model.
- **[learner_perception_model.md](learner_perception_model.md)** — a two-state
  perception model of the reader, written in GNN section order. It is the anchor
  you map onto and then argue with.

The walk-through is named with the GNN pipeline's `*.template.md` marker for
non-model Markdown, so `learner_perception_model.md` is the only model source a
directory-level parse picks up (the pipeline's own discovery predicate also
excludes `README.md`). That keeps the verification command below free of
"invalid file" noise from this prose.

The point of the exercise is not that category theory reduces to a matrix
specification. It is the opposite: writing the model down shows exactly which of
your notions survive the translation, and where they do not fit. Section 2 of
the walk-through keeps that boundary explicit.

## Verification

The repository currently pins GNN `v5.4.0` at
`e2bba8ae2bb5c656558a59cfa5927229f3f4e436`.
Run `./run.sh setup` to provision the parser named by the
[pin](../.github/gnn-pin.json), then run `./run.sh gnn`. The conformance check
parses `learner_perception_model.md` and requires a `True` verdict from the
strict GNN type checker.

To inspect the parser and checker artifacts, use a separate checkout of
[GNN v5.4.0](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/tree/e2bba8ae2bb5c656558a59cfa5927229f3f4e436).
From that checkout, point `CATEGORY_GNN_MODELS` to this repository's `gnn/`
directory and write the results to a temporary directory.

```bash
uv sync --frozen --python 3.14
CATEGORY_GNN_MODELS=/absolute/path/to/ActiveInferenceCategoryTheory/gnn
category_gnn_output=$(mktemp -d)
uv run --frozen --no-sync python src/gnn/main.py --only-steps "3,5" \
  --target-dir "$CATEGORY_GNN_MODELS" --output-dir "$category_gnn_output"
```

Open `3_gnn_output/gnn_processing_results.json` under the output directory
and confirm it lists the learner model. Step 5 checks the declared dimensions
and consistency. Compare the two hand-computed posteriors in the exercise
with the model's likelihood matrix and prior.

The earlier manual GNN v5.1.0 run at
`75c834bd8519dc7b5adc4d24f16bf393cfd1ecdf` parsed one model and serialized 22
formats. Its type checker reported zero errors, zero warnings and 21 parameters.

## License

These materials are dedicated to the public domain under
[CC0 1.0](../LICENSE), like the rest of this repository, per
[CONTRIBUTING.md](../CONTRIBUTING.md). The model specification here is original
to this repository. The upstream GNN v5.4.0 source is licensed under
[Apache-2.0](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/e2bba8ae2bb5c656558a59cfa5927229f3f4e436/LICENSE) for its tooling and
[CC BY 4.0](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/e2bba8ae2bb5c656558a59cfa5927229f3f4e436/LICENSES/CC-BY-4.0.txt) for its specification and documentation
(see its [NOTICE](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/e2bba8ae2bb5c656558a59cfa5927229f3f4e436/NOTICE)).
