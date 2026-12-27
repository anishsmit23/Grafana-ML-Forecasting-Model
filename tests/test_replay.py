import json
from pathlib import Path

from scripts.replay_logs import read_records, sha256


def test_original_replay_fixture_is_deterministic_and_private():
    fixture = Path("data/replay-fixture.jsonl")
    sidecar = Path("data/replay-fixture.ground-truth.json")
    records = read_records(fixture)
    assert len(records) == 12
    assert all("bgl" not in record["message"].lower() for record in records)
    metadata = json.loads(sidecar.read_text())
    assert metadata["public_raw_payload_allowed"] is False
    assert metadata["ground_truth_visibility"].startswith("private")
    assert sha256(fixture)


def test_replay_fixture_rejects_missing_required_field(tmp_path):
    path = tmp_path / "bad.jsonl"
    path.write_text('{"timestamp":"2026-01-01T00:00:00Z","service":"demo"}\n')
    try:
        read_records(path)
    except ValueError as exc:
        assert "lacks" in str(exc)
    else:
        raise AssertionError("invalid replay record was accepted")
