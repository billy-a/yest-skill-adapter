#!/usr/bin/env python3
"""Shared read-only helpers for yest-skill-adapter scripts.

Zero-dependency Python 3.10+ stdlib module. Never modifies files or spawns subprocesses.
"""

from __future__ import annotations

import hashlib
import math
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}
SKIP_HASH_FILES = {".adapter-lock.json", ".DS_Store", "Thumbs.db"}
SKIP_HASH_SUFFIXES = {".pyc", ".pyo"}


def estimate_tokens(text: str) -> int:
    """Transparent ~4 chars/token heuristic for deterministic offline estimates."""
    cleaned = text.strip()
    return math.ceil(len(cleaned) / 4) if cleaned else 0


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Parse standard SKILL.md YAML frontmatter without third-party dependencies."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text

    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return {}, text

    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1 :]).lstrip("\n")
    data: dict[str, Any] = {}
    i = 0
    while i < len(fm_lines):
        line = fm_lines[i]
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or ":" not in line or line.startswith((" ", "\t")):
            i += 1
            continue
        key, raw_val = line.split(":", 1)
        key = key.strip()
        val = raw_val.strip()

        if val in (">-", ">", "|-", "|"):
            block: list[str] = []
            i += 1
            while i < len(fm_lines) and (fm_lines[i].startswith((" ", "\t")) or not fm_lines[i].strip()):
                block.append(fm_lines[i].strip())
                i += 1
            sep = " " if val.startswith(">") else "\n"
            data[key] = sep.join(part for part in block if part).strip()
            continue

        if val == "":
            nested: dict[str, str] = {}
            items: list[str] = []
            i += 1
            while i < len(fm_lines) and fm_lines[i].startswith((" ", "\t")):
                sub = fm_lines[i].strip()
                if sub.startswith("- "):
                    items.append(sub[2:].strip().strip("\"'"))
                elif ":" in sub:
                    sk, sv = sub.split(":", 1)
                    nested[sk.strip()] = sv.strip().strip("\"'")
                i += 1
            data[key] = items if items else nested
            continue

        data[key] = val.strip("\"'")
        i += 1

    return data, body


def is_hex_sha(value: str) -> bool:
    if not (7 <= len(value) <= 40):
        return False
    try:
        int(value, 16)
        return True
    except ValueError:
        return False


def resolve_git_dir(source_dir: Path) -> Path | None:
    """Resolve the .git directory for a repo or git worktree without subprocesses."""
    git_dir = source_dir / ".git"
    if git_dir.is_file():
        content = git_dir.read_text(encoding="utf-8", errors="ignore").strip()
        if content.startswith("gitdir:"):
            git_dir = (source_dir / content.split(":", 1)[1].strip()).resolve()
    return git_dir if git_dir.is_dir() else None


def read_git_commit(source_dir: Path) -> str:
    """Read HEAD commit SHA directly from .git metadata without spawning subprocesses."""
    git_dir = resolve_git_dir(source_dir)
    if git_dir is None:
        return "local-untracked"

    head_file = git_dir / "HEAD"
    if not head_file.is_file():
        return "local-untracked"
    head = head_file.read_text(encoding="utf-8", errors="ignore").strip()
    if not head.startswith("ref:"):
        return head[:40] if is_hex_sha(head) else "local-untracked"

    ref_name = head.split(":", 1)[1].strip()
    ref_file = git_dir / ref_name
    if ref_file.is_file():
        return ref_file.read_text(encoding="utf-8", errors="ignore").strip()[:40]

    packed = git_dir / "packed-refs"
    if packed.is_file():
        for line in packed.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.startswith("#") or " " not in line:
                continue
            sha, name = line.split(" ", 1)
            if name.strip() == ref_name:
                return sha.strip()[:40]
    return "local-untracked"


def is_version_tag(tag_name: str) -> bool:
    if not tag_name:
        return False
    if tag_name[0].isdigit():
        return True
    return len(tag_name) > 1 and tag_name[0] in ("v", "V") and tag_name[1].isdigit()


def read_git_tag(source_dir: Path, commit: str) -> str:
    """Find a Git tag pointing at HEAD commit directly from .git refs (zero subprocess)."""
    if not commit or commit == "local-untracked":
        return ""
    git_dir = resolve_git_dir(source_dir)
    if git_dir is None:
        return ""

    matches: list[str] = []
    tags_dir = git_dir / "refs" / "tags"
    if tags_dir.is_dir():
        for tag_path in sorted(tags_dir.rglob("*")):
            if not tag_path.is_file():
                continue
            sha = tag_path.read_text(encoding="utf-8", errors="ignore").strip()[:40]
            if sha == commit:
                matches.append(tag_path.relative_to(tags_dir).as_posix())

    packed = git_dir / "packed-refs"
    if packed.is_file():
        last_tag: str | None = None
        for line in packed.read_text(encoding="utf-8", errors="ignore").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if stripped.startswith("^"):
                if last_tag and stripped[1:].strip()[:40] == commit:
                    matches.append(last_tag)
                last_tag = None
                continue
            if " " not in stripped:
                last_tag = None
                continue
            sha, ref_name = stripped.split(" ", 1)
            ref_name = ref_name.strip()
            if ref_name.startswith("refs/tags/"):
                tag_name = ref_name[len("refs/tags/") :]
                last_tag = tag_name
                if sha.strip()[:40] == commit:
                    matches.append(tag_name)
            else:
                last_tag = None

    unique = sorted(set(matches))
    if not unique:
        return ""
    version_tags = [t for t in unique if is_version_tag(t)]
    return version_tags[-1] if version_tags else unique[0]


def detect_source_version(source_dir: Path, frontmatter: dict[str, Any], commit: str) -> str:
    """Detect source version from HEAD Git tag or SKILL.md frontmatter metadata.version."""
    git_tag = read_git_tag(source_dir, commit)
    if git_tag:
        return git_tag
    meta = frontmatter.get("metadata")
    if isinstance(meta, dict):
        meta_ver = str(meta.get("version", "")).strip()
        if meta_ver:
            return meta_ver
    top_ver = str(frontmatter.get("version", "")).strip()
    if top_ver:
        return top_ver
    return "unversioned"


def compute_directory_hashes(root: Path) -> tuple[str, dict[str, str]]:
    """Compute per-file SHA-256 hashes and a deterministic directory digest."""
    file_hashes: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        rel_parts = path.relative_to(root).parts
        if any(part in SKIP_DIRS for part in rel_parts):
            continue
        if not path.is_file():
            continue
        if path.name in SKIP_HASH_FILES or path.suffix.lower() in SKIP_HASH_SUFFIXES:
            continue
        rel = path.relative_to(root).as_posix()
        file_hashes[rel] = hashlib.sha256(path.read_bytes()).hexdigest()

    combined = hashlib.sha256()
    for rel in sorted(file_hashes):
        combined.update(f"{rel}:{file_hashes[rel]}\n".encode("utf-8"))
    return combined.hexdigest(), file_hashes
