# LeHome environment setup

For a CPU-only configuration check use [RoboTrace](../robotrace/README.md). The steps below install the full simulator on Linux x86-64. Use a dedicated host and review [Isaac Sim 5.1.0 requirements](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/installation/requirements.html), the NVIDIA driver, CUDA and storage first. Installation can require many gigabytes.

## Install the locked packages

Use Git, uv and Python 3.11. Preserve the two commit identifiers in your run notes. If reproducing an older run, select its recorded revisions before installation.

```bash
git clone https://github.com/YifanLiu-AI/lehome-challenge.git
cd lehome-challenge
git rev-parse HEAD
uv sync --locked --python 3.11
git clone https://github.com/lehome-official/IsaacLab.git third_party/IsaacLab
git -C third_party/IsaacLab rev-parse HEAD
```

The lock covers the root Python dependencies. The Isaac Lab checkout and editable package below are additional inputs. A later exact sync may remove them. Repeat the following steps if the environment is recreated.

```bash
source .venv/bin/activate
./third_party/IsaacLab/isaaclab.sh -i none
uv pip install -e ./source/lehome
uv pip check
python -c 'from importlib.metadata import version; print(version("lerobot"), version("torch"))'
```

Expect LeRobot 0.4.3 and PyTorch 2.7.0 (a CUDA build may append a local version). Resolve dependency conflicts before training. On headless Ubuntu hosts, verify that your system provides the OpenGL, EGL and X11 runtime libraries. Inspect the driver and library errors before changing system-wide packages.

## Next steps

Acquire the challenge assets and merged demonstrations described in the [README](../README.md). [Collect data](datasets.md), [train](training.md) or [evaluate a checkpoint](policy_eval.md). Save the package list with your run record, omitting local paths before sharing.
