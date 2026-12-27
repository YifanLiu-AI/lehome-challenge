"""Build LeHome evaluation plans and compare aggregate episode counts. No simulator import."""

import argparse
import hashlib
import json
from pathlib import Path, PureWindowsPath

import yaml

if __package__:
    from .chart import render
    from .records import PREFIXES, check_result, read_garments, release_file, revision
else:
    from chart import render
    from records import PREFIXES, check_result, read_garments, release_file, revision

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
        or value.strip() != value
        or PureWindowsPath(value).anchor
        or "\\" in value
        or "\x00" in value
        or not Path(value).parts
        or ".." in Path(value).parts
    ):
        raise ValueError("expected a nonempty workspace-relative path")
    return value


def inspect_config(name):
    if name not in POLICIES:
        raise ValueError("unknown policy")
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
    if set(features) != set(expected):
        raise ValueError(
            f"{name}: expected state and the top, left and right RGB cameras"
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
    if (
        any(type(v) is not int for v in (seed, episodes, max_steps))
        or episodes < 1
        or max_steps < 1
        or seed < 0
        or garment not in GARMENTS
    ):
        raise ValueError("invalid seed, episode count, step limit or garment")
    cfg = inspect_config(name)
    checkpoint = cfg["output"] + "/checkpoints/last/pretrained_model"
    required = [
        checkpoint + "/config.json",
        cfg["dataset"] + "/meta/info.json",
        str(release_file("Assets/objects/Challenge_Garment", garment)),
        "third_party/IsaacLab/isaaclab.sh",
    ]
    release = ROOT / required[2]
    count = None
    if release.is_file():
        count = len(read_garments(release))
    return {
        **cfg,
        "garment_count": count,
        "total_episodes": None if count is None else count * episodes,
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


def compare(left, right):
    for row in (left, right):
        check_result(row)
    diff = [k for k in MATCH if left[k] != right[k]]
    if diff:
        raise ValueError("incompatible runs: " + ", ".join(diff))
    result = {
        "synthetic": left["synthetic"],
        "episodes": left["episodes"],
        "policies": [left["policy"], right["policy"]],
        "successes": [left["successes"], right["successes"]],
        "right_minus_left_pp": round(
            100 * (right["successes"] - left["successes"]) / left["episodes"], 4
        ),
        "different_code_revisions": left["revision"] != right["revision"],
    }

    if "garments" in left and "garments" in right:
        result["garments"] = []
        for a, b in zip(left["garments"], right["garments"], strict=True):
            wins = [sum(a["outcomes"]), sum(b["outcomes"])]
            result["garments"].append(
                {
                    "name": a["name"],
                    "attempts": len(a["outcomes"]),
                    "successes": wins,
                    "gain": wins[1] - wins[0],
                }
            )
    return result


def read_result(path):
    return json.loads(path.read_text(encoding="utf-8"))


def escape_cell(name):
    return "".join(
        c if c.isalnum() or c in " _-" else f"&#{ord(c)};"
        for c in " ".join(name.split())
    )


def display_name(name):
    aliases = {"act": "ACT", "dp": "Diffusion Policy", "smolvla": "SmolVLA"}
    text = " ".join(aliases.get(name, name).split())
    # Escape Markdown punctuation so a policy name stays in its own table cell.
    return escape_cell(text)


def as_markdown(result):
    names = [display_name(p) for p in result["policies"]]
    n = result["episodes"]
    lines = [
        "Synthetic example" if result["synthetic"] else "Recorded evaluation",
        "",
        "| Policy | Successful folds | Success rate |",
        "|---|---:|---:|",
    ]
    for name, k in zip(names, result["successes"], strict=True):
        lines.append(f"| {name} | {k}/{n} | {k / n:.1%} |")
    lines.extend(
        [
            "",
            f"{names[1]} vs {names[0]} · {result['right_minus_left_pp']:+g} percentage points",
        ]
    )
    if "garments" in result:
        lines.extend(
            [
                "",
                f"| Garment | {names[0]} | {names[1]} | Extra folds |",
                "|---|---:|---:|---:|",
            ]
        )
        for row in result["garments"]:
            a, b = row["successes"]
            total = row["attempts"]
            label = escape_cell(row["name"])
            lines.append(f"| {label} | {a}/{total} | {b}/{total} | {row['gain']:+d} |")
    if result["different_code_revisions"]:
        lines.extend(["", "These evaluations used different code revisions."])
    return "\n".join(lines)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cmds = cli.add_subparsers(dest="command", required=True)
    cmds.add_parser("demo", help="compare two small example runs and print a table")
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
    c.add_argument("--format", choices=("json", "markdown", "svg"), default="json")
    try:
        a = cli.parse_args(argv)
        if a.command == "demo":
            folder = Path(__file__).resolve().parent / "examples"
            out = compare(
                read_result(folder / "act.json"), read_result(folder / "dp.json")
            )
            if not out["synthetic"]:
                raise ValueError("expected synthetic examples")
            print(as_markdown(out))
            return
        if a.command == "check":
            out = [inspect_config(name) for name in POLICIES]
        elif a.command == "plan":
            out = plan(a.policy, a.seed, a.episodes, a.garment, a.max_steps)
            if a.require_files and out["missing"]:
                raise ValueError("missing: " + ", ".join(out["missing"]))
        else:
            out = compare(read_result(a.left), read_result(a.right))
            if a.format == "svg":
                print(render(out))
                return
            if a.format == "markdown":
                print(as_markdown(out))
                return
    except (ValueError, OSError, KeyError, TypeError, yaml.YAMLError) as exc:
        cli.error(str(exc))
    print(json.dumps(out, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
