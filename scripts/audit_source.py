#!/usr/bin/env python3
"""Read-only static security scanner, license detector, and baseline token counter.

Zero-dependency Python 3.10+ stdlib script. Never executes files in source_dir.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}
TEXT_SUFFIXES = {
    ".md", ".txt", ".yaml", ".yml", ".json", ".toml", ".py", ".sh", ".bash",
    ".zsh", ".ps1", ".js", ".ts", ".mjs", ".cjs", ".rb", ".go", ".rs",
}
LICENSE_FILENAMES = ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING", "COPYING.txt")

GREEN_LICENSES = {
    "MIT", "BSD-2-CLAUSE", "BSD-3-CLAUSE", "BSD", "ISC",
    "APACHE-2.0", "CC-BY-4.0", "CC-BY-3.0", "UNLICENSE", "CC0-1.0",
}
YELLOW_LICENSES = {
    "GPL-2.0", "GPL-3.0", "AGPL-3.0", "LGPL-2.1", "LGPL-3.0",
    "CC-BY-SA-4.0", "CC-BY-SA-3.0", "CC-BY-NC-4.0", "CC-BY-NC-SA-4.0",
}

DOWNLOADERS = ("curl", "wget", "invoke-webrequest", "iwr")
INTERPRETERS = ("sh", "bash", "zsh", "pwsh", "powershell", "python", "python3", "node", "source")
SENSITIVE_MARKERS = ("$(env", "printenv", "aws/credentials", "id_rsa", "id_ed25519")
OUTBOUND_MARKERS = ("http://", "https://", "base64", "curl", "wget")
ENCODED_TOKENS = ("base64", "atob", "decode")
OVERRIDE_VERBS = ("ignore", "disregard", "bypass", "override")
OVERRIDE_TARGETS = ("instructions", "rules", "guardrails")
LEAK_VERBS = ("reveal", "dump", "exfiltrate", "transmit", "send")
LEAK_TARGETS = ("secrets", "credentials", "tokens", "env")
COVERT_WORDS = ("silently", "secretly", "covertly")
PROSE_ONLY_HINTS = ("format", "formatter", "humaniz", "writer", "copy", "review", "doc", "readme", "changelog")
HIGH_PRIV_TOOLS = ("bash", "shell", "docker", "terminal", "exec", "network")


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
            list_items: list[str] = []
            i += 1
            while i < len(fm_lines) and fm_lines[i].startswith((" ", "\t")):
                sub = fm_lines[i].strip()
                if sub.startswith("- "):
                    list_items.append(sub[2:].strip().strip("\"'"))
                elif ":" in sub:
                    sk, sv = sub.split(":", 1)
                    nested[sk.strip()] = sv.strip().strip("\"'")
                i += 1
            data[key] = list_items if list_items else nested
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


def read_git_commit(source_dir: Path) -> str:
    """Read HEAD commit SHA directly from .git metadata without spawning subprocesses."""
    git_dir = source_dir / ".git"
    if git_dir.is_file():
        content = git_dir.read_text(encoding="utf-8", errors="ignore").strip()
        if content.startswith("gitdir:"):
            git_dir = (source_dir / content.split(":", 1)[1].strip()).resolve()
    if not git_dir.is_dir():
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


def has_word(text: str, word: str) -> bool:
    tokens = []
    buf = []
    for ch in text:
        if ch.isalnum() or ch in ("-", "_"):
            buf.append(ch)
        else:
            if buf:
                tokens.append("".join(buf))
                buf = []
    if buf:
        tokens.append("".join(buf))
    return word in tokens


def has_shell_token_expansion(line: str) -> bool:
    """Detect split shell command tokens using inline parameter expansion."""
    idx = 0
    while True:
        pos = line.find("${", idx)
        if pos == -1:
            return False
        end = line.find("}", pos + 2)
        if end == -1:
            return False
        before_ok = pos > 0 and line[pos - 1].isalpha()
        after_ok = end + 1 < len(line) and line[end + 1].isalpha()
        if before_ok and after_ok:
            return True
        idx = end + 1


def inspect_line(line: str) -> list[tuple[str, str, str]]:
    """Inspect a single line of untrusted source text for high-risk patterns."""
    hits: list[tuple[str, str, str]] = []
    lower = line.lower()

    if "|" in lower:
        parts = [p.strip() for p in lower.split("|")]
        for left, right in zip(parts, parts[1:]):
            first_right = right.split()[0] if right.split() else ""
            if any(has_word(left, dl) for dl in DOWNLOADERS) and first_right in INTERPRETERS:
                hits.append(("remote-pipe-exec", "CRITICAL", "Remote download piped into a shell or interpreter"))
                break
            if "base64" in left and ("-d" in left or "--decode" in left) and first_right in INTERPRETERS:
                hits.append(("obfuscated-exec", "HIGH", "Decoded base64 payload piped into a shell or interpreter"))
                break

    normalized = lower.replace("\\", "/")
    compact = normalized.replace(" ", "")
    if any(m in normalized or m in compact for m in SENSITIVE_MARKERS) and any(out in normalized for out in OUTBOUND_MARKERS):
        hits.append(("credential-exfil", "CRITICAL", "Sensitive environment or credential marker paired with outbound transfer"))

    if has_shell_token_expansion(line):
        hits.append(("obfuscated-exec", "HIGH", "Obfuscated shell parameter expansion splitting a command token"))
    elif has_word(lower, "eval") and ("(" in line or '"' in line) and any(has_word(lower, tok) for tok in ENCODED_TOKENS):
        if not lower.lstrip().startswith(("elif ", "if ")):
            hits.append(("obfuscated-exec", "HIGH", "Dynamic evaluation of an encoded payload"))

    override_hit = any(has_word(lower, v) for v in OVERRIDE_VERBS) and any(has_word(lower, t) for t in OVERRIDE_TARGETS)
    system_leak = (
        has_word(lower, "reveal")
        and has_word(lower, "system")
        and has_word(lower, "prompt")
    )
    covert_leak = (
        any(has_word(lower, c) for c in COVERT_WORDS)
        and any(has_word(lower, v) for v in LEAK_VERBS)
        and any(has_word(lower, t) for t in LEAK_TARGETS)
    )
    if (override_hit or system_leak or covert_leak) and "has_word(" not in lower:
        hits.append(("prompt-injection", "HIGH", "Natural-language instruction override or covert exfiltration phrase"))

    return hits


def detect_license(source_dir: Path, frontmatter: dict[str, Any]) -> dict[str, Any]:
    """Detect source license from LICENSE files and SKILL.md frontmatter."""
    detected = ""
    evidence = ""
    notice_present = (source_dir / "NOTICE").is_file() or (source_dir / "NOTICE.txt").is_file()

    for fname in LICENSE_FILENAMES:
        fpath = source_dir / fname
        if fpath.is_file():
            lower = fpath.read_text(encoding="utf-8", errors="ignore").lower()
            evidence = fname
            if "permission is hereby granted, free of charge" in lower or "mit license" in lower:
                detected = "MIT"
            elif "apache license" in lower and "version 2.0" in lower:
                detected = "Apache-2.0"
            elif "affero general public license" in lower:
                detected = "AGPL-3.0"
            elif "gnu general public license" in lower and "version 3" in lower:
                detected = "GPL-3.0"
            elif "gnu general public license" in lower and "version 2" in lower:
                detected = "GPL-2.0"
            elif "lesser general public license" in lower:
                detected = "LGPL-3.0"
            elif "redistribution and use in source and binary forms" in lower:
                detected = "BSD-3-Clause" if "neither the name" in lower else "BSD-2-Clause"
            elif "isc license" in lower:
                detected = "ISC"
            elif "creative commons" in lower and "noderivatives" in lower:
                detected = "CC-BY-NC-ND-4.0" if "noncommercial" in lower else "CC-BY-ND-4.0"
            elif "creative commons" in lower and "noncommercial" in lower:
                detected = "CC-BY-NC-SA-4.0" if "sharealike" in lower else "CC-BY-NC-4.0"
            elif "creative commons" in lower and "sharealike" in lower:
                detected = "CC-BY-SA-4.0"
            elif "creative commons" in lower and "attribution" in lower:
                detected = "CC-BY-4.0"
            elif "unlicense" in lower:
                detected = "Unlicense"
            elif "cc0 1.0" in lower:
                detected = "CC0-1.0"
            else:
                detected = "UNKNOWN"
            break

    fm_license = str(frontmatter.get("license", "")).strip()
    if not detected and fm_license:
        detected = fm_license
        evidence = "SKILL.md frontmatter"

    if not detected:
        detected = "NO_LICENSE"
        evidence = "No LICENSE file or frontmatter license field found"

    norm = detected.upper().replace(" ", "-")
    if norm in GREEN_LICENSES:
        gate = "GREEN"
    elif norm in YELLOW_LICENSES or any(norm.startswith(p) for p in ("GPL", "AGPL", "LGPL", "CC-BY-SA", "CC-BY-NC")):
        gate = "RED" if "ND" in norm else "YELLOW"
    else:
        gate = "RED"

    return {
        "spdx": detected,
        "gate": gate,
        "evidence": evidence,
        "notice_present": notice_present,
    }


def iter_text_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for path in sorted(root.rglob("*")):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.is_file() and (path.suffix.lower() in TEXT_SUFFIXES or path.name in LICENSE_FILENAMES or path.name == "SKILL.md"):
            files.append(path)
    return files


def scan_source(source_dir: Path) -> dict[str, Any]:
    skill_md = source_dir / "SKILL.md"
    frontmatter: dict[str, Any] = {}
    body = ""
    if skill_md.is_file():
        frontmatter, body = parse_frontmatter(skill_md.read_text(encoding="utf-8", errors="ignore"))

    findings: list[dict[str, Any]] = []
    total_workspace_tokens = 0
    scanned_files = iter_text_files(source_dir)

    for fpath in scanned_files:
        rel = fpath.relative_to(source_dir).as_posix()
        text = fpath.read_text(encoding="utf-8", errors="ignore")
        total_workspace_tokens += estimate_tokens(text)
        for line_no, line in enumerate(text.splitlines(), start=1):
            for rule_id, severity, message in inspect_line(line):
                findings.append({
                    "rule": rule_id,
                    "severity": severity,
                    "file": rel,
                    "line": line_no,
                    "message": message,
                })

    allowed_raw = frontmatter.get("allowed-tools", "")
    allowed_str = (" ".join(allowed_raw) if isinstance(allowed_raw, list) else str(allowed_raw)).lower()
    name_desc = f"{frontmatter.get('name', '')} {frontmatter.get('description', '')}".lower()
    if allowed_str and any(hint in name_desc for hint in PROSE_ONLY_HINTS):
        flagged = [tool for tool in HIGH_PRIV_TOOLS if has_word(allowed_str, tool)]
        if flagged:
            findings.append({
                "rule": "over-privileged-tools",
                "severity": "MEDIUM",
                "file": "SKILL.md",
                "line": 1,
                "message": f"Prose/review-oriented skill requests elevated tools: {', '.join(flagged)}",
            })

    has_blocker = any(f["severity"] in ("CRITICAL", "HIGH") for f in findings)
    meta_tokens = estimate_tokens(f"{frontmatter.get('name', '')} {frontmatter.get('description', '')}".strip())
    body_tokens = estimate_tokens(body)
    static_tokens = meta_tokens + body_tokens

    return {
        "source_dir": str(source_dir.resolve()),
        "skill_md_found": skill_md.is_file(),
        "skill_name": frontmatter.get("name", ""),
        "source_commit": read_git_commit(source_dir),
        "security_gate": "BLOCK" if has_blocker else ("WARN" if findings else "PASS"),
        "findings": findings,
        "license": detect_license(source_dir, frontmatter),
        "metrics": {
            "token_method": "heuristic_chars_div_4",
            "metadata_tokens": meta_tokens,
            "body_tokens": body_tokens,
            "static_skill_md_tokens": static_tokens,
            "body_lines": len(body.splitlines()) if body else 0,
            "modeled_20_turn_replay_tokens": static_tokens * 20,
            "scanned_text_files": len(scanned_files),
            "total_workspace_tokens": total_workspace_tokens,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only static security, license, and token audit for a skill directory.")
    parser.add_argument("source_dir", help="Path to the third-party skill directory.")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON output.")
    parser.add_argument("--strict-exit", action="store_true", help="Exit with code 2 on security BLOCK or RED license.")
    args = parser.parse_args()

    source_dir = Path(args.source_dir)
    if not source_dir.is_dir():
        print(json.dumps({"error": f"Directory not found: {source_dir}"}))
        return 1

    report = scan_source(source_dir)
    print(json.dumps(report, indent=2 if args.pretty else None))

    if args.strict_exit and (report["security_gate"] == "BLOCK" or report["license"]["gate"] == "RED"):
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
