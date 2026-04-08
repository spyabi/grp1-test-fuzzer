import argparse
import base64
import csv
import json
import random
from datetime import datetime
from pathlib import Path

from config import (
    SEEDS_DIR,
    QUEUE_DIR,
    CRASHES_DIR,
    HANGS_DIR,
    DEFAULT_TIMEOUT,
    DEFAULT_ITERATIONS,
    MAX_INPUT_LEN,
)
from corpus import CorpusManager
from executor import run_target
from mutator import mutate


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--driver", required=True, help="Path to driver JSON")
    parser.add_argument("--iterations", type=int, default=DEFAULT_ITERATIONS)
    parser.add_argument("--timeout", type=float, default=None, help="Override driver timeout")
    parser.add_argument("--seeds", default=None, help="Optional explicit seeds directory override")
    return parser.parse_args()


def load_driver(driver_path: str) -> dict:
    with open(driver_path, "r", encoding="utf-8") as f:
        return json.load(f)


def ensure_dirs():
    for d in (QUEUE_DIR, CRASHES_DIR, HANGS_DIR):
        d.mkdir(parents=True, exist_ok=True)


def make_run_log_path(driver: dict) -> Path:
    run_ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_name = driver.get("name", "run")
    return Path("findings") / f"{run_ts}_{run_name}_findings.csv"


def extract_bug_name(result) -> str:
    stderr = (result.stderr or "").strip()
    stdout = (result.stdout or "").strip()

    for stream in (stderr, stdout):
        if "Traceback (most recent call last):" in stream:
            lines = stream.splitlines()
            for line in reversed(lines):
                line = line.strip()
                if line:
                    return line.split(":", 1)[0].split(".")[-1]

    if result.returncode is not None and result.returncode != 0:
        return f"ExitCode_{result.returncode}"

    return ""


def classify_category(result, bug_name: str, has_new_coverage: bool) -> str:
    if result.status == "timeout":
        return "hang"
    if result.status in ("nonzero_exit", "error"):
        return "crash"
    if has_new_coverage:
        return "queue"
    if bug_name:
        return "failure"
    return "success"


def init_findings_csv(csv_path: Path):
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "timestamp",
            "iteration",
            "category",
            "mutation",
            "bug_name",
            "returncode",
            "duration",
            "coverage_count",
            "new_edge_count",
            "input_preview",
            "input_b64",
            "argv",
            "stdout",
            "stderr",
        ])


def log_finding(
    csv_path: Path,
    iteration: int,
    mutation: str,
    result,
    data: bytes,
    category: str,
    bug_name: str,
    new_edges: set[str],
):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    preview = repr(data[:80])
    encoded = base64.b64encode(data).decode("ascii")

    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            now,
            iteration,
            category,
            mutation,
            bug_name,
            result.returncode,
            f"{result.duration:.6f}",
            len(result.coverage_edges),
            len(new_edges),
            preview,
            encoded,
            " ".join(result.argv) if result.argv else "",
            (result.stdout or "").strip(),
            (result.stderr or "").strip(),
        ])


def main():
    args = parse_args()
    ensure_dirs()

    driver = load_driver(args.driver)

    findings_csv = make_run_log_path(driver)
    init_findings_csv(findings_csv)

    print(f"[+] Findings log: {findings_csv}")
    print(f"[+] Loaded driver: {driver.get('name', 'unnamed')}")

    if args.seeds:
        seeds_dir = Path(args.seeds)
    elif driver.get("seeds_dir"):
        seeds_dir = Path(driver["seeds_dir"])
    else:
        seeds_dir = SEEDS_DIR / driver.get("type", "generic")

    corpus_mgr = CorpusManager(seeds_dir)
    seeds = corpus_mgr.load_seeds()

    if not seeds:
        print(f"[!] No seeds found in {seeds_dir}")
        return

    print(f"[+] Loaded {len(seeds)} seed(s) from {seeds_dir}")

    timeout = args.timeout if args.timeout is not None else driver.get("timeout", DEFAULT_TIMEOUT)

    # Coverage is optional now. Default is black-box / no coverage.
    coverage_mode = driver.get("coverage_mode", "none")
    use_coverage = coverage_mode != "none"

    global_seen_edges = set()

    for i in range(args.iterations):
        seed = random.choice(seeds)
        mutated, op_name = mutate(seed, seeds, max_len=MAX_INPUT_LEN)

        result = run_target(
            driver=driver,
            input_bytes=mutated,
            timeout=timeout,
        )

        bug_name = extract_bug_name(result)

        if use_coverage:
            new_edges = set(result.coverage_edges) - global_seen_edges
            has_new_coverage = len(new_edges) > 0
        else:
            new_edges = set()
            has_new_coverage = False

        category = classify_category(result, bug_name, has_new_coverage)

        if has_new_coverage:
            global_seen_edges.update(new_edges)
            seeds.append(mutated)

        print(f"\n[iter {i:04d}] op={op_name}")
        print(f"  seed         = {seed!r}")
        print(f"  mutated      = {mutated!r}")
        print(f"  argv         = {result.argv}")
        print(f"  status       = {result.status}")
        print(f"  category     = {category}")
        print(f"  bug_name     = {bug_name}")
        print(f"  rc           = {result.returncode}")
        print(f"  time         = {result.duration:.4f}s")
        print(f"  coverage     = {len(result.coverage_edges)} edges")
        print(f"  new_edges    = {len(new_edges)}")

        if result.stdout:
            print(f"  stdout       = {result.stdout.strip()}")
        if result.stderr:
            print(f"  stderr       = {result.stderr.strip()}")

        log_finding(findings_csv, i, op_name, result, mutated, category, bug_name, new_edges)

    print("\n[+] Fuzzing complete.")


if __name__ == "__main__":
    main()