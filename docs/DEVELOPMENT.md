# Make a change and replay it

[Experiment workflow](PRD.md) · [Quick comparison](../robotrace/README.md) · [Full simulator](installation.md)

## Start on a laptop

From the root of a Git checkout, use [uv](https://docs.astral.sh/uv/) and Python 3.11 or 3.12.

```bash
sh scripts/install.sh --check
python scripts/test.py
```

On Windows, run the second line with Python. Both commands use the [RoboTrace lock](../robotrace/uv.lock). The test runner checks the example table, reads all three recipes, invokes the evaluation argument parser and exercises the recording logic with simulated outcomes. It never imports Isaac Sim or starts a training job.

## Keep the simulator separate

The root [pyproject.toml](../pyproject.toml) and [uv.lock](../uv.lock) describe the Linux simulation and training environment. Keep the external Isaac Lab revision and the dataset revision with each result. See [installation](installation.md) before syncing at the repository root.

| Change | Check |
|---|---|
| Camera names or action width | Read [the actual observations](../source/lehome/lehome/tasks/bedroom/garment_bi_v2.py) and run the configuration tests |
| New policy | Follow [the adapter example](policy_eval.md#bring-your-own-policy) and run one fixed-seed simulation |
| Release list or report fields | Edit [records.py](../robotrace/records.py). It owns the ordered garment list, validated outcomes and the saved report |
| How a comparison reads | Use the two shirt examples in [trace_plan.py](../robotrace/trace_plan.py) and regenerate [shirts.svg](../robotrace/examples/shirts.svg) |

## Before using a result in a report

Compare both methods with the same garment order, trials, step limit, task, seed, simulator and dataset. Revisit a loss on a single garment even when the overall score went up. Save the separate JSON files and the code revision. Summary-only reports from earlier versions remain readable. Use the full simulator to check any claim about actual policy performance.
