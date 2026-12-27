"""Optional simulator summaries. This module has no third-party dependencies."""

import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PREFIXES = {
    "top_long": "Top_Long",
    "top_short": "Top_Short",
    "pant_long": "Pant_Long",
    "pant_short": "Pant_Short",
}


def revision():
    try:
        root = subprocess.check_output(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=ROOT,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        if Path(root).resolve() != ROOT:
            return "unversioned"
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (FileNotFoundError, subprocess.CalledProcessError):
        return "unversioned"


def release_file(base, garment):
    if garment == "custom":
        return Path(base) / "Release" / "Release_test_list.txt"
    name = PREFIXES[garment]
    return Path(base) / "Release" / name / (name + ".txt")


def read_garments(path):
    """Use one ordered release list for planning, running and recording."""
    names = [
        line.strip()
        for line in path.read_text(encoding="utf-8-sig").splitlines()
        if line.strip()
    ]
    if not names:
        raise ValueError("the release list is empty")
    return names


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
    if type(row["synthetic"]) is not bool or row["garment"] not in PREFIXES:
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

    if "garments" in row:
        groups = row["garments"]
        if not isinstance(groups, list) or not groups:
            raise ValueError("expected a nonempty garment breakdown")
        names, wins, attempts = [], 0, 0
        for group in groups:
            if not isinstance(group, dict):
                raise TypeError("invalid garment row")
            name, outcomes = group.get("name"), group.get("outcomes")
            if (
                not isinstance(name, str)
                or not name.strip()
                or name != name.strip()
                or "\n" in name
                or "\r" in name
                or not isinstance(outcomes, list)
                or not outcomes
                or not all(type(v) is bool for v in outcomes)
            ):
                raise ValueError("expected a garment name and boolean outcomes")
            if len(outcomes) * len(groups) != row["episodes"]:
                raise ValueError("incomplete attempts for " + name)
            names.append(name)
            wins += sum(outcomes)
            attempts += len(outcomes)
        if hashlib.sha256("\n".join(names).encode()).hexdigest() != digest:
            raise ValueError("garment names or order differ from the release list")
        if wins != row["successes"] or attempts != row["episodes"]:
            raise ValueError("garment breakdown does not match totals")


def load_metadata(args):
    """Reject incomplete provenance before allocating a simulation instance."""
    if not args.result_json and not args.run_metadata:
        return None
    if not args.result_json or not args.run_metadata:
        raise ValueError("--result_json and --run_metadata must be supplied together")
    target = Path(args.result_json)
    if target.exists() or not target.parent.is_dir():
        raise ValueError("choose a new output file in an existing directory")
    if args.use_random_seed or args.seed < 0 or args.garment_type not in PREFIXES:
        raise ValueError("use a fixed nonnegative seed and a standard garment category")
    if args.num_envs != 1 or min(args.max_steps, args.num_episodes, args.step_hz) <= 0:
        raise ValueError("expected one environment, positive steps, episodes and Hz")
    fields = ("policy", "dataset", "dataset_revision", "checkpoint", "simulator")
    source = json.loads(Path(args.run_metadata).read_text(encoding="utf-8"))
    if not isinstance(source, dict):
        raise TypeError("expected a JSON object")
    if any(not isinstance(source.get(f), str) or not source[f].strip() for f in fields):
        raise ValueError("required metadata: " + ", ".join(fields))
    rev = revision()
    if rev == "unversioned":
        raise ValueError("run from a Git checkout to record the code revision")
    return {**{f: source[f] for f in fields}, "revision": rev}


def save_record(args, metadata, groups):
    """Publish only complete, ordered evaluations and never overwrite an earlier run."""
    path = release_file(args.garment_cfg_base_path, args.garment_type)
    names = read_garments(path)
    if names != [group["garment_name"] for group in groups]:
        raise ValueError("garment order or count differs from the release list")
    if any(len(group["metrics"]) != args.num_episodes for group in groups):
        raise ValueError("incomplete episode counts")
    outcomes = [m["success"] for g in groups for m in g["metrics"]]
    if any(type(v) not in (bool, int, float) or v not in (0, 1) for v in outcomes):
        raise ValueError("invalid episode outcome")
    result = {
        **metadata,
        "synthetic": False,
        "seed": args.seed,
        "garment": args.garment_type,
        "max_steps": args.max_steps,
        "task": args.task,
        "task_description": args.task_description,
        "step_hz": args.step_hz,
        "use_ee_pose": args.use_ee_pose,
        "release_sha256": hashlib.sha256("\n".join(names).encode()).hexdigest(),
        "episodes": len(outcomes),
        "successes": sum(bool(v) for v in outcomes),
        "garments": [
            {
                "name": group["garment_name"],
                "outcomes": [bool(m["success"]) for m in group["metrics"]],
            }
            for group in groups
        ],
    }
    check_result(result)
    payload = json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
    with Path(args.result_json).open("x", encoding="utf-8") as stream:
        stream.write(payload)
    return result
