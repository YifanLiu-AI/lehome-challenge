# Evaluate a folding policy

Start with a trained checkpoint and one list of garments. The evaluator tries each garment several times, resets the policy between attempts, then reports how many folds succeeded.

[Plan a run offline](../robotrace/README.md) · [Set up the simulator](installation.md) · [Train an ACT checkpoint](training.md)

## Run ACT on long-sleeved tops

Activate the simulator environment in the repository root. Check that the checkpoint contains `config.json` and its weights. The dataset folder needs `meta/info.json` and the training metadata. The evaluation list for long-sleeved tops is `Assets/objects/Challenge_Garment/Release/Top_Long/Top_Long.txt`.

```bash
python -m scripts.eval \
  --policy_type lerobot \
  --policy_path outputs/train/act_top_long/checkpoints/last/pretrained_model \
  --dataset_root Datasets/example/top_long_merged \
  --garment_type top_long --num_episodes 5 --max_steps 600 --seed 42 \
  --enable_cameras --headless --device cpu
```

Each garment gets five attempts, with up to 600 simulation steps per attempt. `--headless` keeps the display off while `--enable_cameras` provides camera inputs. `--device cpu` selects the simulator device. The [policy loader](../scripts/utils/evaluation.py) uses CUDA when available.

To evaluate a different model, change the checkpoint and supply its matching training metadata. For SmolVLA, set `--task_description` to the instruction used during training. The default is `fold the garment on the table`.

## Pick a garment list

| Category | File under `Assets/objects/Challenge_Garment/Release/` |
|---|---|
| `top_long` | `Top_Long/Top_Long.txt` |
| `top_short` | `Top_Short/Top_Short.txt` |
| `pant_long` | `Pant_Long/Pant_Long.txt` |
| `pant_short` | `Pant_Short/Pant_Short.txt` |
| `custom` | `Release_test_list.txt` |

For a single garment, place its name on a line in the custom list and use `--garment_type custom` for a console run. Use a standard category to save a comparable result.

## Save the result

Prepare [run.json](../robotrace/README.md) with the policy name, dataset, dataset revision, checkpoint and simulator version. Add `--run_metadata run.json --result_json act-result.json` to your evaluation command. Pick a fresh filename for each run. Use a Git checkout, one environment and a fixed seed.

The evaluator checks the order of garments and the number of completed attempts. It records the Git commit, list fingerprint, step limit and outcomes alongside your five fields. Use the same settings when comparing checkpoints. A larger success count from a longer test means very little on its own.

## Bring your own policy

The bundled name `custom` runs a [random-action example](../scripts/eval_policy/example_participant_policy.py). Give your implementation a distinct name. For example, this small adapter returns the current joint positions so that you can check the observation layout in simulation before connecting a model.

Save this file as `scripts/eval_policy/hold_position.py`.

```python
import numpy as np

from .base_policy import BasePolicy
from .registry import PolicyRegistry


@PolicyRegistry.register("hold_position")
class HoldPosition(BasePolicy):
    def select_action(self, observation):
        joints = np.asarray(observation["observation.state"], dtype=np.float32)
        if joints.shape != (12,) or not np.isfinite(joints).all():
            raise ValueError("expected twelve finite joint positions")
        return joints.copy()
```

Add `from .hold_position import HoldPosition` to [the policy imports](../scripts/eval_policy/__init__.py). Run the evaluation command above with `--policy_type hold_position`. The name on the command line must match the decorator. The [registry](../scripts/eval_policy/registry.py) passes `device` and, when set, `model_path` to the constructor. The inherited [base class](../scripts/eval_policy/base_policy.py) accepts extra keyword arguments.

The [bimanual environment](../source/lehome/lehome/tasks/bedroom/garment_bi_v2.py) returns the left arm's six joint values followed by the right arm's six. In joint mode return a 12-element NumPy array in that order. Clear history in `reset()` if your policy uses previous frames.

| Observation key | Value for one environment |
|---|---|
| `observation.state` | Twelve joint values |
| `observation.images.top_rgb` | Overhead image |
| `observation.images.left_rgb` | Left camera image |
| `observation.images.right_rgb` | Right camera image |
| `observation.top_depth` | Overhead depth in millimetres |

Camera images arrive as height × width × channels. The [LeRobot adapter](../scripts/eval_policy/lerobot_policy.py) moves the channel dimension first, divides RGB values by 255 and adds a batch dimension. The three checked-in training recipes use RGB and joint state.
