"""Build LeHome evaluation plans and compare aggregate episode counts. No simulator import."""

import argparse
import hashlib
import json
from pathlib import Path

import yaml

if __package__:
    from .records import PREFIXES, release_file, revision
else:
    from records import PREFIXES, release_file, revision

ROOT = Path(__file__).resolve().parent.parent
POLICIES = {"act": "act", "dp": "diffusion", "smolvla": "smolvla"}
GARMENTS = tuple(PREFIXES)
MATCH = (
    "dataset",
    "dataset_revision",
    "garment",
    "seed",
    "max_steps",
    "episodes",
    "simulator",
    "synthetic",
    "task",
    "task_description",
    "step_hz",
    "use_ee_pose",
    "release_sha256",
)


def check_path(value):
    if (
        not isinstance(value, str)
        or not value.strip()
        or Path(value).is_absolute()
        or ".." in Path(value).parts
    ):
        raise ValueError("expected a nonempty workspace-relative path")
    return value


def inspect_config(name):
    data = (ROOT / "configs" / f"train_{name}.yaml").read_bytes()
    doc = yaml.safe_load(data)
    policy = doc["policy"]
    if policy["type"] != POLICIES[name]:
        raise ValueError(f"{name}: policy type mismatch")
    features = policy["input_features"]
    expected = {"observation.state": ("STATE", [12])}
    expected.update(
        {
            f"observation.images.{cam}_rgb": ("VISUAL", [3, 480, 640])
            for cam in ["top", "left", "right"]
        }
    )
    for key, (kind, shape) in expected.items():
        if features[key]["type"] != kind or features[key]["shape"] != shape:
            raise ValueError(f"{name}: incompatible {key}")
    action = policy["output_features"]["action"]
    if action["type"] != "ACTION" or action["shape"] != [12]:
        raise ValueError(f"{name}: expected a 12-dimensional action")
    for key in ("steps", "batch_size"):
        if type(doc[key]) is not int or doc[key] < 1:
            raise ValueError(f"{key} must be a positive integer")
    return {
        "policy": policy["type"],
        "config_sha256": hashlib.sha256(data).hexdigest(),
        "dataset": check_path(doc["dataset"]["root"]),
        "output": check_path(doc["output_dir"]),
        "steps": doc["steps"],
        "batch_size": doc["batch_size"],
    }


def plan(name, seed=42, episodes=5, garment="top_long", max_steps=600):
    if episodes < 1 or max_steps < 1 or seed < 0 or garment not in GARMENTS:
        raise ValueError("invalid seed, episode count, step limit or garment")
    cfg = inspect_config(name)
    checkpoint = cfg["output"] + "/checkpoints/last/pretrained_model"
    required = [
        checkpoint + "/config.json",
        cfg["dataset"] + "/meta/info.json",
        str(release_file("Assets/objects/Challenge_Garment", garment)),
        "third_party/IsaacLab/isaaclab.sh",
    ]
    return {
        **cfg,
        "revision": revision(),
        "seed": seed,
        "episodes": episodes,
        "garment": garment,
        "max_steps": max_steps,
        "missing": [p for p in required if not (ROOT / p).is_file()],
        "argv": [
            "python",
            "-m",
            "scripts.eval",
            "--policy_type",
            "lerobot",
            "--policy_path",
            checkpoint,
            "--dataset_root",
            cfg["dataset"],
            "--garment_type",
            garment,
            "--num_episodes",
            str(episodes),
            "--max_steps",
            str(max_steps),
            "--seed",
            str(seed),
            "--enable_cameras",
            "--headless",
            "--device",
            "cpu",
        ],
    }


def check_result(row):
    if not isinstance(row, dict):
        raise TypeError("expected a JSON object")
    for key in (
        "policy",
        "dataset",
        "dataset_revision",
        "simulator",
        "checkpoint",
        "revision",
        "task",
        "task_description",
        "release_sha256",
    ):
        if not isinstance(row[key], str) or not row[key].strip():
            raise ValueError(f"missing {key}")
    if type(row["synthetic"]) is not bool or row["garment"] not in GARMENTS:
        raise ValueError("invalid origin or garment")
    if type(row["use_ee_pose"]) is not bool:
        raise ValueError("invalid action space")
    digest = row["release_sha256"]
    if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        raise ValueError("expected a SHA-256 release list fingerprint")
    for key in ("episodes", "successes", "seed", "max_steps", "step_hz"):
        if type(row[key]) is not int or row[key] < 0:
            raise ValueError(f"invalid {key}")
    if (
        not row["episodes"]
        or not row["step_hz"]
        or not row["max_steps"]
        or row["successes"] > row["episodes"]
    ):
        raise ValueError("invalid episode counts or step limit")


def compare(left, right):
    for row in (left, right):
        check_result(row)
    diff = [k for k in MATCH if left[k] != right[k]]
    if diff:
        raise ValueError("incompatible runs: " + ", ".join(diff))
    return {
        "synthetic": left["synthetic"],
        "episodes": left["episodes"],
        "policies": [left["policy"], right["policy"]],
        "successes": [left["successes"], right["successes"]],
        "right_minus_left_pp": round(
            100 * (right["successes"] - left["successes"]) / left["episodes"], 4
        ),
        "different_code_revisions": left["revision"] != right["revision"],
    }


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cmds = cli.add_subparsers(dest="command", required=True)
    cmds.add_parser("check", help="validate all three checked-in training recipes")
    p = cmds.add_parser(
        "plan", help="print a JSON plan without launching the simulator"
    )
    p.add_argument("policy", choices=POLICIES)
    p.add_argument("--garment", choices=GARMENTS, default="top_long")
    p.add_argument("--episodes", type=int, default=5)
    p.add_argument("--max-steps", type=int, default=600)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--require-files", action="store_true")
    c = cmds.add_parser("compare")
    c.add_argument("left", type=Path)
    c.add_argument("right", type=Path)
    try:
        a = cli.parse_args(argv)
        if a.command == "check":
            out = [inspect_config(name) for name in POLICIES]
        elif a.command == "plan":
            out = plan(a.policy, a.seed, a.episodes, a.garment, a.max_steps)
            if a.require_files and out["missing"]:
                raise ValueError("missing: " + ", ".join(out["missing"]))
        else:
            out = compare(
                json.loads(a.left.read_text(encoding="utf-8")),
                json.loads(a.right.read_text(encoding="utf-8")),
            )
    except (ValueError, OSError, KeyError, TypeError, yaml.YAMLError) as exc:
        cli.error(str(exc))
    print(json.dumps(out, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
