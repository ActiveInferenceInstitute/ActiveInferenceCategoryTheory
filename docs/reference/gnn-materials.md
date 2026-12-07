# GNN materials and conformance

The [`gnn/`](../../gnn/README.md) folder supports the *Map the model* activity in
the [Connections unit](../../IntroAdventureSyllabus.md#connections) of the syllabus.
It holds exactly one GNN model source plus a walk-through:

| File | Role |
| --- | --- |
| [`gnn/README.md`](../../gnn/README.md) | Orientation to the activity and the verification result. |
| [`gnn/learner_perception_model.md`](../../gnn/learner_perception_model.md) | The model: a two-state perception model of the reader, written in GNN section order. |
| [`gnn/map_the_model.template.md`](../../gnn/map_the_model.template.md) | The exercise: a starting category-theory-to-GNN correspondence, a hand-worked perception update, and how to run your own model. |

[`../../.github/GNN.md`](../../.github/GNN.md) is the pointer that records what the
conformance step parses and why the model is not named `*.gnn.md`.

## The pin

The upstream parser is pinned in [`../../.github/gnn-pin.json`](../../.github/gnn-pin.json),
a curated pin rather than a lockfile. Its schema is `gnn-importer-pin/v1` and it
records:

| Field | Value |
| --- | --- |
| `repository` | `ActiveInferenceInstitute/Generalized_Notation_Notation` |
| `tag` | `v6.0.0` |
| `revision` | `574a43ed25670d52e1e6c0a8418ab25cb2f47041` |
| `recorded` | `2026-12-06` |
| `spec_files` | `gnn/learner_perception_model.md` |

`./run.sh setup` validates the pin record (repository, tag shape, 40-hex
revision) before it installs anything, then installs exactly that revision;
`./run.sh gnn` validates the same record before it imports the parser, then
asserts the imported `gnn.__version__` matches `tag`, parses
`gnn/learner_perception_model.md`, checks its syntax, and runs the GNN type
checker with `strict=True`. A malformed pin record stops either script with a
message. `validate_gnn_files` returns `True` when every file validates, `2` when
files are invalid or none were found, and `False` on a hard failure; the job
requires exactly `True`, so a `2` fails the arm instead of passing as truthy.
`./run.sh tests` pins that contract down offline: it stubs the parser and checks
all three outcomes. In CI `setup`, `docs`, `tests`, and `gnn` are steps of the
`gate` job, the last named `gnn conformance (pinned)`.

Change the pin only when the conformance target intentionally moves, and
re-verify the model afterwards: [`../../.github/AUTOMATION.md`](../../.github/AUTOMATION.md)
records that editing rule.

## Why the walk-through is named `*.template.md`

The GNN pipeline's directory discovery treats `*.template.md` as non-model
Markdown (and also excludes `README.md`). Naming the walk-through
`map_the_model.template.md` means that pointing the pipeline at `gnn/` parses
exactly one model source, `learner_perception_model.md`, with no "invalid file"
noise from the prose. Do not rename it to a bare `*.md` unless you also adjust
the pipeline invocation.

## Run the check locally

```bash
./run.sh setup   # installs the pinned parser; needs network
./run.sh gnn     # parse + type-check (strict); prints gnn-version, result, type-checker-result
```

If the pinned parser is unavailable, `./run.sh gnn` reports it missing and
exits with code 2. The docs and hermetic test arms can run independently. To
inspect parser output for the current pin, follow the [upstream steps 3 and 5
instructions](../../gnn/README.md#verification).

### Historical GNN v5.1.0 run

A manual run at `75c834bd8519dc7b5adc4d24f16bf393cfd1ecdf` parsed one model,
serialized 22 formats without parse failures, and reported zero errors, zero
warnings and 21 parameters. The exercise’s hand-computed posteriors were checked
independently against [`learner_perception_model.md`](../../gnn/learner_perception_model.md).

## License

These materials are dedicated to the public domain under
[CC0 1.0](../../LICENSE), like the rest of the repository, per
[CONTRIBUTING.md](../../CONTRIBUTING.md). The model specification is original to
this repository. The source for pinned GNN v6.0.0 is licensed under
[Apache-2.0](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/574a43ed25670d52e1e6c0a8418ab25cb2f47041/LICENSE) for its tooling and
[CC BY 4.0](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/574a43ed25670d52e1e6c0a8418ab25cb2f47041/LICENSES/CC-BY-4.0.txt) for its specification and documentation
(see its [NOTICE](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/574a43ed25670d52e1e6c0a8418ab25cb2f47041/NOTICE)).

## Pin admission boundary

`gnn_pin_contract.load_pin` admits the supported legacy schema, exact repository,
tag shape, and lowercase 40-character revision before provisioning or parser
import. This is record admission, not installed-source authentication.
The conformance checker requires the literal result `True`; `2` and `False`
are not passes.
