"""Opt-in replay of original fixture logs into a private demonstration stack.

The default fixture is original synthetic data owned by this project. A supplied
BGL file is accepted only when --verify-bgl-sha256 matches the user's verified
local file. Ground truth is metadata for the harness, never detector input.
"""

import argparse
import hashlib
import json
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

DEFAULT_FIXTURE = Path("data/replay-fixture.jsonl")
DEFAULT_GROUND_TRUTH = Path("data/replay-fixture.ground-truth.json")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_records(path: Path) -> list[dict[str, Any]]:
    records = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            record = json.loads(line)
            if not isinstance(record, dict):
                raise ValueError(f"Replay line {line_number} is not a JSON object")
            for key in ("timestamp", "service", "level", "message"):
                if key not in record:
                    raise ValueError(f"Replay line {line_number} lacks {key}")
            records.append(record)
    return records


def post(url: str, payload: Any, timeout: int = 10) -> Any:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response) if response.length else None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, default=DEFAULT_FIXTURE)
    parser.add_argument("--ground-truth", type=Path, default=DEFAULT_GROUND_TRUTH)
    parser.add_argument("--endpoint", default="http://localhost:8080/replay")
    parser.add_argument("--delay", type=float, default=0.0)
    parser.add_argument("--verify-bgl-sha256")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.fixture.name.startswith("BGL") and not args.verify_bgl_sha256:
        raise SystemExit("BGL replay requires --verify-bgl-sha256 for the local file")
    if args.verify_bgl_sha256 and sha256(args.fixture) != args.verify_bgl_sha256:
        raise SystemExit("Verified BGL checksum does not match")
    records = read_records(args.fixture)
    metadata = {
        "fixture": args.fixture.as_posix(),
        "fixture_sha256": sha256(args.fixture),
        "ground_truth_sidecar": args.ground_truth.as_posix(),
        "ground_truth_sha256": sha256(args.ground_truth)
        if args.ground_truth.exists()
        else None,
        "records": len(records),
        "started_at": datetime.now(UTC).isoformat(),
        "dry_run": args.dry_run,
    }
    if args.dry_run:
        print(json.dumps(metadata, indent=2))
        return
    for record in records:
        post(args.endpoint, record)
        if args.delay:
            time.sleep(args.delay)
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
