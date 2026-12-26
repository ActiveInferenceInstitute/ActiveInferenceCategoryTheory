# `.github/` — CI and repository automation

Workflows and the pinned metadata that back this repository's automated checks.
There is no application code here; the checks are thin Python scripts, and
[`../run.sh`](../run.sh) is their single entry point.

| Path | Purpose |
| --- | --- |
| [`workflows/docs.yml`](workflows/docs.yml) | The `docs` workflow: one job, `gate` (displayed as `docs gate`), running the offline `links and metadata` step, the hermetic `gate unit tests (hermetic)` step, the `education contract` step, and the network-dependent `gnn conformance (pinned)` step. |
| [`scripts/check_docs.py`](scripts/check_docs.py) | Validates relative Markdown links, tracked YAML, `CITATION.cff` keys, and documentation-index coverage. |
| [`scripts/check_education.py`](scripts/check_education.py) | Validates `education-contract.json` and its declared bundles against `specs/education/schema.json` and the coherence rules. Run by `./run.sh contract`. |
| [`scripts/tests/test_check_education.py`](scripts/tests/test_check_education.py) | Hermetic unit tests for the education contract gate. Run by `./run.sh tests`. |
| [`scripts/tests/test_check_gnn.py`](scripts/tests/test_check_gnn.py) | Hermetic unit tests for the conformance gate: `True` passes, `2` and `False` fail, with the parser stubbed. Run by `./run.sh tests`. |
| [`scripts/check_gnn.py`](scripts/check_gnn.py) | Parses and type-checks `gnn/learner_perception_model.md` against the pinned parser; validates the pin record before importing it. |
| [`scripts/setup_gate.py`](scripts/setup_gate.py) | Validates the pin record, then installs `requirements-gate.txt` and the parser pinned in `gnn-pin.json`. |
| [`scripts/measure_arms.py`](scripts/measure_arms.py) | Measures each arm and writes the receipts and rendered tables in [`../docs/arm-runtimes.md`](../docs/arm-runtimes.md); `--check` validates the receipts and re-renders without running an arm. |
| [`requirements-gate.txt`](requirements-gate.txt) | The one dependency set the `docs` and `gnn` arms share; the `tests` arm needs none. |
| [`gnn-pin.json`](gnn-pin.json) | The pinned Generalized Notation Notation revision, schema `gnn-importer-pin/v1`: tag `v6.0.0`, commit `fe5f9cc0d717e71e3855e0029843da4cc98ef3d4`, recorded `2026-12-06`. |
| [`dependabot.yml`](dependabot.yml) | Dependabot configuration for GitHub Actions updates. |
| [`GNN.md`](GNN.md) | Pointer to the pinned GNN conformance check: the model source it validates and why that file is not named `*.gnn.md`. |

## Running the gates locally

```bash
./run.sh docs      # links, YAML/CFF metadata, index coverage — offline
./run.sh tests     # gate unit tests, parser stubbed — offline
./run.sh contract  # education pointer + bundle validation — offline
./run.sh setup     # one environment for the docs and gnn arms; needs network
./run.sh gnn       # parse + type-check against the pinned parser
```

[`../docs/guides/run-guide.md`](../docs/guides/run-guide.md) lists every arm,
[`../docs/guides/validation.md`](../docs/guides/validation.md) explains the offline checks, and
[`../docs/reference/gnn-materials.md`](../docs/reference/gnn-materials.md) explains the conformance
check.

## Editing rules

- Workflows pin actions by commit SHA; keep the pinned revisions and do not edit
  them as part of a documentation change. The interpreter comes from
  `ActiveInferenceInstitute/.github/.github/actions/setup-python-uv@7159e67315330aac8e414aebae0ad1e999a41448`.
- The workflow holds no copy of a command: it calls `./run.sh` arms, so a change
  to a check belongs in the script and never in the YAML.
- `gnn-pin.json` is a curated pin, not a lockfile; change it only when the GNN
  conformance target intentionally moves, and re-verify the model afterwards.
- Measured numbers live only in [`../docs/arm-runtimes.md`](../docs/arm-runtimes.md);
  regenerate them with `./run.sh measure` instead of typing them into prose.
