# LeHome Challenge 2026 · Garment folding experiments

**Can a pair of robot arms learn to fold a shirt?** This repository keeps the training recipes and evaluation setup for the 2026 LeHome competition. Start with two small example runs to see what changed between policies.

The experiments were specific to the competition. The chart below uses synthetic data so that anyone can replay the comparison on a laptop.

[中文上手指南](robotrace/README.md) · [Train a policy](docs/training.md) · [Evaluate a checkpoint](docs/policy_eval.md) · [LeHome competition](https://lehome-challenge.com/)

[![RoboTrace](https://github.com/YifanLiu-AI/lehome-challenge/actions/workflows/robotrace.yml/badge.svg)](https://github.com/YifanLiu-AI/lehome-challenge/actions/workflows/robotrace.yml) [![Python 3.11](https://img.shields.io/badge/Python-3.11-306998)](pyproject.toml) [![LeRobot 0.4.3](https://img.shields.io/badge/LeRobot-0.4.3-087f73)](uv.lock) [![Isaac Sim 5.1.0](https://img.shields.io/badge/Isaac%20Sim-5.1.0-4c7319)](pyproject.toml) [![Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-686868)](LICENSE)

[![In this synthetic example, a two-fold gain hides a loss on the blue shirt.](robotrace/examples/shirts.svg)](robotrace/examples/shirts-dp.json)

## Compare two runs on your laptop

Imagine one policy folds two shirts in five attempts. A second policy manages three. Did both get the same shirts and the same time to finish?

[RoboTrace](robotrace/README.md) checks the garment list, dataset version, seed and step budget before it compares the scores. Try the two sample runs with [uv](https://docs.astral.sh/uv/) and Git. A laptop is enough for this example.

```bash
git clone https://github.com/YifanLiu-AI/lehome-challenge.git
cd lehome-challenge/robotrace
uv run --locked python trace_plan.py demo
```

The command prints this table using [two small example files](robotrace/examples/). These numbers are synthetic.

| Policy | Successful folds | Success rate |
|---|---:|---:|
| ACT | 2/5 | 40.0% |
| Diffusion Policy | 3/5 | 60.0% |

That extra fold is worth **20 percentage points** here. Change the seed in a copy of one of the files and compare again. RoboTrace will tell you which setting changed.

## Which shirt got harder?

In the chart above, the new policy folds two more shirts overall. It also loses one successful fold on the blue shirt. The striped shirt accounts for the entire gain. Recreate the chart from the two sample reports, then open `folds.svg` in a browser.

```bash
uv run --locked python trace_plan.py compare examples/shirts-act.json examples/shirts-dp.json --format svg > folds.svg
```

Choose `--format markdown` to paste a table into a lab notebook. Leave the option out for JSON.

## Plan a run

Stay in `robotrace/`. Pick a policy, then see which files you need before starting the simulator.

```bash
uv run --locked python trace_plan.py check
uv run --locked python trace_plan.py plan act --episodes 5 --seed 42
```

Look at `missing` for the files to prepare and `argv` for the evaluation command. Five attempts **per garment** means 20 attempts for a list of four garments.

| Start with | What the robot learns | Training settings |
|---|---|---|
| ACT | Predict a short sequence of moves at a time | [Batch 16](configs/train_act.yaml) |
| Diffusion Policy | Refine a noisy action sequence into a plan | [Batch 16](configs/train_dp.yaml) |
| SmolVLA | Use a written instruction alongside camera views | [Batch 32](configs/train_smolvla.yaml) |

All three recipes train for 30,000 steps. They share a view from above, one camera on each arm and twelve joint values.

## Reproduce the competition setup

On a Linux machine with a compatible NVIDIA GPU, start in the repository root. The simulator uses a separate Python environment.

1. [Set up Isaac Sim and LeRobot](docs/installation.md). If you have the competition image, see the [container guide](docs/docker_installation.md).
2. Put the [garment assets](https://huggingface.co/datasets/lehome/asset_challenge) in `Assets/` and the [demonstrations](https://huggingface.co/datasets/lehome/dataset_challenge_merged) in `Datasets/example/`.
3. Train your first policy with `lerobot-train --config_path=configs/train_act.yaml`, or go straight to [evaluation](docs/policy_eval.md) with an existing checkpoint.
4. [Save a result from each run](robotrace/README.md) and compare them from the `robotrace/` directory.

```bash
uv run --locked python trace_plan.py compare act-result.json dp-result.json --format markdown
```

## Project map

| Directory | Where to start |
|---|---|
| [configs/](configs/) | Choose the training recipe and data folder |
| [source/lehome/](source/lehome/) | Inspect the simulated scene, observations and success criteria |
| [scripts/](scripts/) | Collect demonstrations, register a policy and run evaluation |
| [robotrace/](robotrace/) | Check settings and compare complete runs without loading the simulator |
| [docs/](docs/) | Read the [experiment workflow](docs/PRD.md) or [development guide](docs/DEVELOPMENT.md) |

## Competition resources

[Collect demonstrations](docs/datasets.md) · [Write a custom policy](docs/policy_eval.md#bring-your-own-policy) · [Run the offline tests](scripts/test.py) · [Competition machine setup scripts](https://github.com/YifanLiu-AI/lehome)

Built on [LeHome](https://github.com/lehome-official/lehome-challenge), [Isaac Lab](https://github.com/isaac-sim/IsaacLab), [LeRobot](https://github.com/huggingface/lerobot) and [Marble](https://marble.worldlabs.ai/). [Apache 2.0](LICENSE) covers the source. Check each dataset, simulator and checkpoint for its own terms.
