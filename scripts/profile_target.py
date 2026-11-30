#!/usr/bin/env python3
"""Read-only target context fingerprinter for project, app, or global skill adaptation.

Zero-dependency Python 3.10+ stdlib script. Inspects manifest markers and harness folders.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

JS_FRAMEWORKS = {
    "next": "Next.js",
    "react": "React",
    "vue": "Vue",
    "svelte": "Svelte",
    "astro": "Astro",
    "vite": "Vite",
    "tailwindcss": "Tailwind CSS",
    "fastify": "Fastify",
    "express": "Express",
    "hono": "Hono",
    "vitest": "Vitest",
    "jest": "Jest",
    "@playwright/test": "Playwright",
    "zod": "Zod",
    "prisma": "Prisma",
    "drizzle-orm": "Drizzle",
    "eslint": "ESLint",
    "@biomejs/biome": "Biome",
    "prettier": "Prettier",
    "typescript": "TypeScript",
}


def detect_js_stack(target_dir: Path) -> list[str]:
    pkg_file = target_dir / "package.json"
    if not pkg_file.is_file():
        return []
    found = ["Node.js"]
    try:
        pkg = json.loads(pkg_file.read_text(encoding="utf-8", errors="ignore"))
    except json.JSONDecodeError:
        return found

    deps: dict[str, Any] = {}
    for section in ("dependencies", "devDependencies", "peerDependencies"):
        if isinstance(pkg.get(section), dict):
            deps.update(pkg[section])

    for dep_name, label in JS_FRAMEWORKS.items():
        if dep_name in deps:
            found.append(label)
    return found


def detect_other_stacks(target_dir: Path) -> list[str]:
    found: list[str] = []
    if (target_dir / "tsconfig.json").is_file():
        found.append("TypeScript")
    if (target_dir / "pyproject.toml").is_file() or (target_dir / "requirements.txt").is_file():
        found.append("Python")
        py_text = ""
        if (target_dir / "pyproject.toml").is_file():
            py_text = (target_dir / "pyproject.toml").read_text(encoding="utf-8", errors="ignore").lower()
        elif (target_dir / "requirements.txt").is_file():
            py_text = (target_dir / "requirements.txt").read_text(encoding="utf-8", errors="ignore").lower()
        for pkg, label in (("fastapi", "FastAPI"), ("django", "Django"), ("pytest", "pytest"), ("ruff", "Ruff")):
            if pkg in py_text:
                found.append(label)
    if (target_dir / "go.mod").is_file():
        found.append("Go")
    if (target_dir / "Cargo.toml").is_file():
        found.append("Rust")
    if (target_dir / "pom.xml").is_file() or (target_dir / "build.gradle").is_file():
        found.append("Java")
    if (target_dir / "Dockerfile").is_file() or (target_dir / "docker-compose.yml").is_file():
        found.append("Docker")
    return found


def detect_agent_files_and_harnesses(target_dir: Path) -> tuple[list[str], list[str]]:
    instruction_files = [
        name for name in ("AGENTS.md", "CLAUDE.md", "GEMINI.md", ".cursorrules")
        if (target_dir / name).is_file()
    ]
    harness_dirs = [
        rel for rel in (".agents/skills", ".agent/skills", ".claude/skills", ".cursor/skills", ".github/skills")
        if (target_dir / rel).is_dir()
    ]
    return instruction_files, harness_dirs


def recommend_harness(harness_dirs: list[str]) -> tuple[str, str]:
    if ".claude/skills" in harness_dirs and ".agents/skills" not in harness_dirs:
        return "claude-code", ".claude/skills"
    if ".cursor/skills" in harness_dirs and ".agents/skills" not in harness_dirs:
        return "cursor", ".cursor/skills"
    return "universal", ".agents/skills"


def profile_target(target_dir: Path) -> dict[str, Any]:
    stack_items = list(dict.fromkeys(detect_js_stack(target_dir) + detect_other_stacks(target_dir)))
    instruction_files, harness_dirs = detect_agent_files_and_harnesses(target_dir)
    recommended_harness, recommended_dir = recommend_harness(harness_dirs)

    personal_style_path = Path.home() / ".agents" / "personal-style.md"

    return {
        "target_dir": str(target_dir.resolve()),
        "detected_stack": stack_items,
        "agent_instruction_files": instruction_files,
        "workspace_skill_dirs": harness_dirs,
        "recommended_harness": recommended_harness,
        "recommended_output_base": recommended_dir,
        "personal_style_exists": personal_style_path.is_file(),
        "personal_style_path": str(personal_style_path),
        "token_budgets": {
            "strict": 800,
            "balanced": 1500,
            "standard": 3000,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Profile a project/app workspace for skill adaptation.")
    parser.add_argument("target_dir", nargs="?", default=".", help="Target project or app directory (default: .)")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON output.")
    args = parser.parse_args()

    target_dir = Path(args.target_dir)
    if not target_dir.is_dir():
        print(json.dumps({"error": f"Directory not found: {target_dir}"}))
        return 1

    print(json.dumps(profile_target(target_dir), indent=2 if args.pretty else None))
    return 0


if __name__ == "__main__":
    sys.exit(main())
