#!/usr/bin/env python3
"""Schema validator, cross-harness portability linter, and Before/After Token Scorecard.

Read-only, zero-dependency Python 3.10+ stdlib script.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

STANDARD_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
CLAUDE_OVERLAY_KEYS = {
    "disable-model-invocation", "context", "agent", "argument-hint", "hooks", "model", "effort", "when_to_use",
}
BUDGET_LIMITS = {"strict": 800, "balanced": 1500, "standard": 3000}
FORBIDDEN_NAME_WORDS = ("anthropic", "claude")


def estimate_tokens(text: str) -> int:
    cleaned = text.strip()
    return math.ceil(len(cleaned) / 4) if cleaned else 0


def is_valid_skill_name(name: str) -> bool:
    if not name or len(name) > 64 or name.startswith("-") or name.endswith("-") or "--" in name:
        return False
    return all(("a" <= ch <= "z") or ("0" <= ch <= "9") or ch == "-" for ch in name)


def extract_markdown_links(text: str) -> list[str]:
    """Extract inline Markdown link targets [label](href) without complex regexes."""
    links: list[str] = []
    idx = 0
    length = len(text)
    while idx < length:
        start_bracket = text.find("[", idx)
        if start_bracket == -1:
            break
        end_bracket = text.find("]", start_bracket + 1)
        if end_bracket == -1:
            break
        if end_bracket + 1 < length and text[end_bracket + 1] == "(":
            end_paren = text.find(")", end_bracket + 2)
            if end_paren != -1:
                raw_href = text[end_bracket + 2 : end_paren].strip()
                href = raw_href.split("#", 1)[0].split()[0] if raw_href else ""
                if href:
                    links.append(href)
                idx = end_paren + 1
                continue
        idx = end_bracket + 1
    return links


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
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


def measure_skill(skill_dir: Path) -> dict[str, Any]:
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return {"exists": False, "meta_tokens": 0, "body_tokens": 0, "static_tokens": 0, "body_lines": 0}
    fm, body = parse_frontmatter(skill_md.read_text(encoding="utf-8", errors="ignore"))
    meta_tokens = estimate_tokens(f"{fm.get('name', '')} {fm.get('description', '')}".strip())
    body_tokens = estimate_tokens(body)
    return {
        "exists": True,
        "frontmatter": fm,
        "body": body,
        "meta_tokens": meta_tokens,
        "body_tokens": body_tokens,
        "static_tokens": meta_tokens + body_tokens,
        "body_lines": len(body.splitlines()),
    }


def is_local_link(href: str) -> bool:
    return not href.startswith(("http://", "https://", "mailto:", "#"))


def validate_skill(
    source_dir: Path | None,
    output_dir: Path,
    target: str,
    budget: str,
) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    out_data = measure_skill(output_dir)
    if not out_data["exists"]:
        return {
            "status": "FAIL",
            "errors": [f"Missing SKILL.md in {output_dir}"],
            "warnings": [],
            "scorecard": {},
        }

    fm: dict[str, Any] = out_data["frontmatter"]
    body: str = out_data["body"]

    name = str(fm.get("name", "")).strip()
    if not name:
        errors.append("Missing required frontmatter field: name")
    else:
        if not is_valid_skill_name(name):
            errors.append(f"Invalid skill name '{name}': use lowercase letters, digits, and single hyphens (<=64 chars).")
        if any(word in name for word in FORBIDDEN_NAME_WORDS):
            errors.append(f"Skill name '{name}' contains a restricted vendor term.")

    desc = str(fm.get("description", "")).strip()
    if not desc:
        errors.append("Missing required frontmatter field: description")
    else:
        lower_desc = desc.lower()
        if len(desc) > 1024:
            errors.append(f"Description exceeds 1024 characters ({len(desc)} chars).")
        if lower_desc.startswith("you are ") or lower_desc.startswith("proactively"):
            errors.append("Description starts with 'You are' or 'PROACTIVELY'; rewrite in direct third-person.")
        if "do not" not in lower_desc:
            warnings.append("Description lacks an explicit 'DO NOT trigger for:' negative boundary.")
        if out_data["meta_tokens"] > 120:
            warnings.append(f"Metadata tokens ({out_data['meta_tokens']}) exceed recommended lean target (<=120).")

    allowed_keys = STANDARD_KEYS | (CLAUDE_OVERLAY_KEYS if target == "claude-code" else set())
    unknown_keys = sorted(set(fm.keys()) - allowed_keys)
    if unknown_keys:
        errors.append(f"Unsupported frontmatter key(s) for target '{target}': {', '.join(unknown_keys)}")

    if target != "claude-code":
        if "$ARGUMENTS" in body:
            errors.append("Found Claude-only '$ARGUMENTS' placeholder in SKILL.md body.")
        if "Task tool" in body or "TodoWrite" in body:
            errors.append("Found Claude-specific tool name ('Task tool' or 'TodoWrite') in SKILL.md body.")

    if out_data["body_lines"] > 500:
        errors.append(f"SKILL.md body has {out_data['body_lines']} lines (hard limit: 500).")

    budget_cap = BUDGET_LIMITS[budget]
    if out_data["body_tokens"] > budget_cap:
        warnings.append(f"Body tokens ({out_data['body_tokens']}) exceed '{budget}' budget ({budget_cap}).")

    seen_targets: set[Path] = set()
    for href in extract_markdown_links(body):
        if not is_local_link(href):
            continue
        linked = (output_dir / href).resolve()
        try:
            linked.relative_to(output_dir.resolve())
        except ValueError:
            errors.append(f"Relative link escapes skill directory: {href}")
            continue
        if not linked.exists():
            errors.append(f"Broken relative link in SKILL.md: {href}")
            continue
        if linked.is_file() and linked.suffix.lower() == ".md":
            seen_targets.add(linked)

    for ref_file in seen_targets:
        ref_text = ref_file.read_text(encoding="utf-8", errors="ignore")
        for nested_href in extract_markdown_links(ref_text):
            if not is_local_link(nested_href):
                continue
            nested_path = (ref_file.parent / nested_href).resolve()
            if nested_path != (output_dir / "SKILL.md").resolve() and nested_path.suffix.lower() == ".md":
                warnings.append(
                    f"Chained local Markdown link (>1 level) in {ref_file.relative_to(output_dir).as_posix()}: {nested_href}"
                )

    scorecard: dict[str, Any] = {
        "token_method": "heuristic_chars_div_4",
        "target_harness": target,
        "budget_tier": budget,
        "after": {
            "metadata_tokens": out_data["meta_tokens"],
            "body_tokens": out_data["body_tokens"],
            "static_skill_md_tokens": out_data["static_tokens"],
            "body_lines": out_data["body_lines"],
            "modeled_20_turn_replay_tokens": out_data["static_tokens"] * 20,
        },
    }

    if source_dir and source_dir.resolve() != output_dir.resolve():
        src_data = measure_skill(source_dir)
        meta_map = fm.get("metadata") if isinstance(fm.get("metadata"), dict) else {}
        for req_key in ("adapted_from", "source_commit", "source_license"):
            if not meta_map.get(req_key):
                warnings.append(f"Missing provenance metadata key: metadata.{req_key}")
        if not ((output_dir / "ATTRIBUTION.md").is_file() or (output_dir / "LICENSE").is_file()):
            warnings.append("Missing ATTRIBUTION.md or LICENSE in adapted output directory.")

        before_static = src_data["static_tokens"]
        after_static = out_data["static_tokens"]
        saved_static = before_static - after_static
        pct = round((saved_static / before_static) * 100, 1) if before_static > 0 else 0.0
        scorecard["before"] = {
            "metadata_tokens": src_data["meta_tokens"],
            "body_tokens": src_data["body_tokens"],
            "static_skill_md_tokens": before_static,
            "body_lines": src_data["body_lines"],
            "modeled_20_turn_replay_tokens": before_static * 20,
        }
        scorecard["delta"] = {
            "static_tokens_saved": saved_static,
            "reduction_percent": pct,
            "modeled_20_turn_tokens_saved": saved_static * 20,
            "note": "Modeled 20-turn input-replay estimate before prompt caching.",
        }

    return {
        "status": "FAIL" if errors else "PASS",
        "errors": errors,
        "warnings": warnings,
        "scorecard": scorecard,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate an adapted skill and compute Before/After Token Scorecard.")
    parser.add_argument("source_dir", help="Original source skill directory (pass same path as output_dir for self-check).")
    parser.add_argument("output_dir", help="Compiled output skill directory.")
    parser.add_argument(
        "--target",
        choices=("universal", "antigravity", "claude-code", "codex", "cursor"),
        default="universal",
        help="Target harness for frontmatter and syntax validation.",
    )
    parser.add_argument(
        "--budget",
        choices=("strict", "balanced", "standard"),
        default="balanced",
        help="Body token budget tier.",
    )
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON output.")
    args = parser.parse_args()

    src = Path(args.source_dir)
    out = Path(args.output_dir)
    if not out.is_dir():
        print(json.dumps({"status": "FAIL", "errors": [f"Output directory not found: {out}"]}))
        return 1

    result = validate_skill(src if src.is_dir() else None, out, args.target, args.budget)
    print(json.dumps(result, indent=2 if args.pretty else None))
    return 0 if result["status"] == "PASS" else 2


if __name__ == "__main__":
    sys.exit(main())
