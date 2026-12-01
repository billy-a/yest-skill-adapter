#!/usr/bin/env python3
"""Read-only upstream update diff and local-edit detector for adapted skills.

Zero-dependency Python 3.10+ stdlib script. Never modifies files or spawns subprocesses.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from _common import (
    compute_directory_hashes,
    detect_source_version,
    parse_frontmatter,
    read_git_commit,
)


def read_skill_frontmatter(skill_dir: Path) -> dict[str, Any]:
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return {}
    fm, _ = parse_frontmatter(skill_md.read_text(encoding="utf-8", errors="ignore"))
    return fm


def check_update(adapted_dir: Path, latest_source_dir: Path) -> dict[str, Any]:
    """Compare an adapted skill's lockfile (or legacy frontmatter) against the latest upstream source."""
    latest_fm = read_skill_frontmatter(latest_source_dir)
    latest_commit = read_git_commit(latest_source_dir)
    latest_version = detect_source_version(latest_source_dir, latest_fm, latest_commit)
    latest_digest, latest_file_hashes = compute_directory_hashes(latest_source_dir)
    current_output_digest, _ = compute_directory_hashes(adapted_dir)

    latest_info = {
        "version": latest_version,
        "commit": latest_commit,
        "digest_sha256": latest_digest,
        "file_count": len(latest_file_hashes),
    }

    lockfile = adapted_dir / ".adapter-lock.json"
    if not lockfile.is_file():
        adapted_fm = read_skill_frontmatter(adapted_dir)
        meta = adapted_fm.get("metadata") if isinstance(adapted_fm.get("metadata"), dict) else {}
        return {
            "status": "NO_LOCKFILE_LEGACY",
            "lockfile_found": False,
            "adapted_skill_dir": str(adapted_dir.resolve()),
            "latest_source_dir": str(latest_source_dir.resolve()),
            "locked_source": {
                "url_or_path": str(meta.get("adapted_from", "")),
                "version": str(meta.get("source_version", "") or "unversioned"),
                "commit": str(meta.get("source_commit", "") or "unknown"),
                "license": str(meta.get("source_license", "") or str(adapted_fm.get("license", ""))),
                "digest_sha256": "",
            },
            "latest_source": latest_info,
            "upstream_added": [],
            "upstream_modified": [],
            "upstream_removed": [],
            "local_edits_detected": None,
            "current_output_digest_sha256": current_output_digest,
            "locked_output_digest_sha256": "",
            "adaptation": {
                "adapted_at": str(meta.get("adapted_at", "")),
                "target_harness": str(meta.get("target_harness", "")),
                "detected_stack": [],
                "kept_focus": [],
                "pruned_focus": [],
            },
            "next_step": (
                "Legacy adapted skill without .adapter-lock.json. Run scripts/audit_source.py --hashes "
                "on latest_source_dir before reading or merging changes, then write .adapter-lock.json."
            ),
        }

    raw_lock = json.loads(lockfile.read_text(encoding="utf-8"))
    if not isinstance(raw_lock, dict):
        raise ValueError(".adapter-lock.json root must be a JSON object.")

    locked_source = raw_lock.get("source") if isinstance(raw_lock.get("source"), dict) else {}
    adaptation = raw_lock.get("adaptation") if isinstance(raw_lock.get("adaptation"), dict) else {}

    locked_file_hashes = locked_source.get("file_hashes")
    upstream_added: list[str] = []
    upstream_modified: list[str] = []
    upstream_removed: list[str] = []

    if isinstance(locked_file_hashes, dict) and len(locked_file_hashes) > 0:
        locked_keys = set(locked_file_hashes.keys())
        latest_keys = set(latest_file_hashes.keys())
        upstream_added = sorted(latest_keys - locked_keys)
        upstream_removed = sorted(locked_keys - latest_keys)
        upstream_modified = sorted(
            key for key in (locked_keys & latest_keys)
            if str(locked_file_hashes[key]) != latest_file_hashes[key]
        )

    locked_digest = str(locked_source.get("digest_sha256", "")).strip()
    locked_commit = str(locked_source.get("commit", "")).strip()
    locked_version = str(locked_source.get("version", "")).strip()

    if locked_digest:
        has_change = (latest_digest != locked_digest) or bool(upstream_added or upstream_modified or upstream_removed)
    else:
        has_change = (
            bool(upstream_added or upstream_modified or upstream_removed)
            or (bool(locked_commit) and latest_commit != "local-untracked" and locked_commit != latest_commit)
            or (bool(locked_version) and latest_version != "unversioned" and locked_version != latest_version)
        )

    status = "UPDATE_AVAILABLE" if has_change else "UP_TO_DATE"

    locked_output_digest = str(adaptation.get("output_digest_sha256", "")).strip()
    local_edits_detected: bool | None = (
        current_output_digest != locked_output_digest if locked_output_digest else None
    )

    if status == "UP_TO_DATE":
        next_step = "Adapted skill matches the locked upstream digest; no update needed."
    else:
        next_step = (
            "Run scripts/audit_source.py --hashes on latest_source_dir BEFORE reading or merging "
            "upstream changes. Hard-block on HIGH/CRITICAL security findings or RED license."
        )

    return {
        "status": status,
        "lockfile_found": True,
        "schema_version": raw_lock.get("schema_version"),
        "adapter_version": raw_lock.get("adapter_version", ""),
        "adapted_skill_dir": str(adapted_dir.resolve()),
        "latest_source_dir": str(latest_source_dir.resolve()),
        "locked_source": {
            "url_or_path": str(locked_source.get("url_or_path", "")),
            "version": locked_version or "unversioned",
            "commit": locked_commit or "local-untracked",
            "license": str(locked_source.get("license", "")),
            "digest_sha256": locked_digest,
        },
        "latest_source": latest_info,
        "upstream_added": upstream_added,
        "upstream_modified": upstream_modified,
        "upstream_removed": upstream_removed,
        "local_edits_detected": local_edits_detected,
        "current_output_digest_sha256": current_output_digest,
        "locked_output_digest_sha256": locked_output_digest,
        "adaptation": {
            "adapted_at": str(adaptation.get("adapted_at", "")),
            "scope": str(adaptation.get("scope", "")),
            "target_harness": str(adaptation.get("target_harness", "")),
            "budget": str(adaptation.get("budget", "")),
            "detected_stack": adaptation.get("detected_stack", []),
            "kept_focus": adaptation.get("kept_focus", []),
            "pruned_focus": adaptation.get("pruned_focus", []),
        },
        "next_step": next_step,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Read-only check for upstream skill updates and local customizations."
    )
    parser.add_argument("adapted_skill_dir", help="Path to the existing adapted skill directory.")
    parser.add_argument("latest_source_dir", help="Path to the latest upstream source skill directory.")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON output.")
    args = parser.parse_args()

    adapted_dir = Path(args.adapted_skill_dir)
    latest_source_dir = Path(args.latest_source_dir)
    if not adapted_dir.is_dir():
        print(json.dumps({"error": f"Adapted skill directory not found: {adapted_dir}"}))
        return 1
    if not latest_source_dir.is_dir():
        print(json.dumps({"error": f"Latest source directory not found: {latest_source_dir}"}))
        return 1

    try:
        report = check_update(adapted_dir, latest_source_dir)
    except (json.JSONDecodeError, ValueError, OSError) as exc:
        print(json.dumps({"error": f"Failed to read .adapter-lock.json: {exc}"}))
        return 1

    print(json.dumps(report, indent=2 if args.pretty else None))
    return 0


if __name__ == "__main__":
    sys.exit(main())
