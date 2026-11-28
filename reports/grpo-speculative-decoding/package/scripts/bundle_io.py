"""Input/output integrity helpers; analytical selections/formulas live in the notebook."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


class DataReadinessError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def inside(root: Path, name: str) -> Path:
    """Refuse absolute paths, escapes, and symlinks outside the bundle."""
    rel = Path(name)
    if rel.is_absolute() or ".." in rel.parts:
        raise ValueError(f"Expected a bundle-relative path: {name!r}")
    result = (root / rel).resolve()
    result.relative_to(root.resolve())
    return result


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def verify_manifest(root: Path, manifest_name: str) -> list[str]:
    manifest = inside(root, manifest_name)
    checked = []
    for line in manifest.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        digest, name = line.split("  ", 1)
        path = inside(root, name)
        if len(digest) != 64 or not path.is_file() or sha256_file(path) != digest:
            raise AssertionError(f"SHA256 mismatch or missing file: {name}")
        checked.append(name)
    if len(checked) != len(set(checked)):
        raise AssertionError("Duplicate manifest paths")
    return checked


def require_sources(root: Path) -> dict:
    required = ["data/runs.csv", "data/steps.csv", "data/responses.jsonl",
                "data/requests.csv", "data/timers.csv", "data/settings.csv",
                "data/release.json", "data/manifest.sha256", "data/provenance.json"]
    missing = [name for name in required if not inside(root, name).is_file()]
    release = {}
    if inside(root, "data/release.json").is_file():
        release = json.loads(inside(root, "data/release.json").read_text(encoding="utf-8"))
    if missing or release.get("status") != "COMPLETE_INPUTS":
        details = release.get("missing_sources", [])
        raise DataReadinessError(
            "Input bundle is incomplete; report results must not be reconstructed from old plots. "
            f"Missing files: {missing}. Missing sources: {details}"
        )
    checked = set(verify_manifest(root, "data/manifest.sha256"))
    uncovered = set(required) - {"data/manifest.sha256"} - checked
    if uncovered:
        raise AssertionError(f"Input manifest does not cover required files: {sorted(uncovered)}")
    return release
