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
    name = PREFIXES[garment]
    return Path(base) / "Release" / name / (name + ".txt")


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
    names = [
        n.strip() for n in path.read_text(encoding="utf-8").splitlines() if n.strip()
    ]
    if not names or names != [group["garment_name"] for group in groups]:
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
    }
    payload = json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
    with Path(args.result_json).open("x", encoding="utf-8") as stream:
        stream.write(payload)
    return result
