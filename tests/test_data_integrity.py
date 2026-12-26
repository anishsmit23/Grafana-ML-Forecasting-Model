import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path("data/tracebench-subset")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def test_committed_subset_hashes_match_finalized_lf_bytes():
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["line_endings"] == "LF"
    assert manifest["scenario_count"] == len(manifest["scenarios"])
    for entry in manifest["scenarios"]:
        assert "\\" not in entry["source_path"]
        assert "\\" not in entry["subset_path"]
        assert not entry["source_path"].startswith("/")
        assert not entry["subset_path"].startswith("/")
        path = ROOT / entry["subset_path"]
        data = path.read_bytes()
        assert b"\r\n" not in data, f"CRLF found in {path}"
        assert _sha256(data) == entry["subset_sha256"], f"Hash mismatch for {path}"
        assert len(data) == entry["subset_bytes"]
        assert entry["source_sha256"] != entry["subset_sha256"]


def test_integrity_check_detects_changed_byte_and_crlf(tmp_path):
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    entry = manifest["scenarios"][0]
    original = (ROOT / entry["subset_path"]).read_bytes()
    changed = bytearray(original)
    changed[-1] = ord("\n") if changed[-1] != ord("\n") else ord("x")
    assert _sha256(bytes(changed)) != entry["subset_sha256"]
    crlf = original.replace(b"\n", b"\r\n")
    assert b"\r\n" in crlf
    assert _sha256(crlf) != entry["subset_sha256"]


def test_git_blob_hashes_are_platform_independent():
    """Compare committed blobs, not a platform-converted working tree."""
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    for entry in manifest["scenarios"]:
        path = entry["subset_path"]
        blob = subprocess.check_output(["git", "show", f"HEAD:{ROOT.as_posix()}/{path}"])
        assert b"\r\n" not in blob
        assert _sha256(blob) == entry["subset_sha256"]


def test_reproduction_versions_are_recorded():
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["format_version"] >= 2
    for name in ("python", "numpy", "pandas", "scikit-learn"):
        assert manifest["tool_versions"][name]
    assert (ROOT / "NOTICE.md").exists()