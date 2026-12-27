# LeHome Challenge · Garment manipulation

[![RoboTrace](https://github.com/YifanLiu-AI/lehome-challenge/actions/workflows/robotrace.yml/badge.svg)](https://github.com/YifanLiu-AI/lehome-challenge/actions/workflows/robotrace.yml) [![Python 3.11](https://img.shields.io/badge/Python-3.11-306998)](pyproject.toml) [![LeRobot 0.4.3](https://img.shields.io/badge/LeRobot-0.4.3-087f73)](uv.lock) [![Isaac Sim 5.1.0](https://img.shields.io/badge/Isaac%20Sim-5.1.0-4c7319)](pyproject.toml) [![Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-686868)](LICENSE)

A research workspace for the [ICRA LeHome Challenge](https://lehome-challenge.com/). Compare ACT, Diffusion Policy and SmolVLA on garment manipulation. Start with the offline configuration checks before reserving a GPU.

[Offline planning](robotrace/README.md) · [Simulator setup](docs/installation.md) · [Datasets](docs/datasets.md) · [Training](docs/training.md) · [Evaluation](docs/policy_eval.md) · [Upstream](https://github.com/lehome-official/lehome-challenge)

## 1. Check the recipes on a laptop

From this checkout, use [uv](https://docs.astral.sh/uv/) inside the independent `robotrace` project. It only needs Python and PyYAML. Running `uv sync` in the repository root selects a much larger simulator environment.

```bash
cd robotrace
uv sync --locked
uv run --locked python trace_plan.py check
uv run --locked python trace_plan.py plan act --episodes 5 --seed 42
uv run --locked python trace_plan.py compare examples/act.json examples/dp.json
uv run --locked python -m unittest -v
```

The first command after setup validates three recipes. The plan records the Git revision, recipe digest, expected checkpoint, missing prerequisites and evaluation arguments. A fresh checkout should list missing assets. The comparison uses **synthetic counts** (2/5 against 3/5). It demonstrates the arithmetic only. Nothing starts Isaac Sim, uploads data or moves hardware.

## 2. Choose a policy

All three checked-in configurations use a 12-value state, three RGB views (top, left and right), a 12-value action, and 30,000 training steps. Match the checkpoint to the training dataset metadata.

| Policy | Recipe | Batch | Output |
|---|---|---:|---|
| ACT | [train_act.yaml](configs/train_act.yaml) | 16 | `outputs/train/act_top_long` |
| Diffusion | [train_dp.yaml](configs/train_dp.yaml) | 16 | `outputs/train/dp_top_long` |
| SmolVLA | [train_smolvla.yaml](configs/train_smolvla.yaml) | 32 | `outputs/train/smolvla_top_long` |

## 3. Reproduce an evaluation on a simulator host

Use a separate Linux x86-64 host with the required NVIDIA driver and a compatible GPU. The root [locked environment](uv.lock) pins Isaac Sim 5.1.0, LeRobot 0.4.3 and PyTorch 2.7.0. Review upstream terms, disk requirements and dataset access before downloading. The CPU flag selects the simulation device. The policy code selects CUDA when available.

1. Return to the repository root. Follow [native installation](docs/installation.md) or the [container notes](docs/docker_installation.md). Record the exact Isaac Lab revision separately.
2. Obtain the [challenge assets](https://huggingface.co/datasets/lehome/asset_challenge) in `Assets/` and [merged demonstrations](https://huggingface.co/datasets/lehome/dataset_challenge_merged) in `Datasets/example/`. Record dataset revisions and check that `top_long_merged/meta/info.json` exists.
3. Activate the root environment. To train ACT, run `lerobot-train --config_path=configs/train_act.yaml`. With an existing compatible checkpoint, skip training.
4. From the repository root, review this command and run it only after the assets, checkpoint and device are ready.

```bash
python -m scripts.eval \
  --policy_type lerobot \
  --policy_path outputs/train/act_top_long/checkpoints/last/pretrained_model \
  --dataset_root Datasets/example/top_long_merged \
  --garment_type top_long --num_episodes 5 --max_steps 600 --seed 42 \
  --enable_cameras --headless --device cpu
```

To export a machine-readable summary, add `--run_metadata run.json --result_json act-result.json` to the command. Prepare [five provenance fields](robotrace/README.md) first. The evaluator counts all episodes across the ordered garment list and refuses to overwrite an existing report. Exceptions propagate after cleanup. Omit both flags for console-only evaluation.

Choose `top_long`, `top_short`, `pant_long` or `pant_short` for standard evaluations. For a console-only custom run, use `--garment_type custom` with `Assets/objects/Challenge_Garment/Release/Release_test_list.txt`. Each listed garment gets its own episode budget. Before publishing a score, include a checkpoint identifier, release list, seed, step budget, successes, attempted episodes and failures. The CI badge covers offline checks only.

## Scope and attribution

This workspace builds on [LeHome](https://github.com/lehome-official/lehome-challenge), [Isaac Lab](https://github.com/isaac-sim/IsaacLab), [LeRobot](https://github.com/huggingface/lerobot) and [Marble](https://marble.worldlabs.ai/). For hardware collection, review the [teleoperation and calibration guide](docs/datasets.md) separately. Source is distributed under [Apache 2.0](LICENSE). External datasets, simulators and checkpoints have their own terms.
