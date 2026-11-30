# Yest Skill Adapter

Audit third-party Agent Skills for security and license compliance, then distill and compile them into lean, portable skills tailored to your project stack, personal style, and target coding agent.

## Why Adapt Instead of Installing Raw?

Public skill directories have grown rapidly, but installing community skills verbatim introduces three common problems:

1. **Context bloat compounds on every turn.** Coding agents replay active system prompts, skill metadata, and loaded `SKILL.md` instructions on every turn of a conversation. Every 1,000 static tokens kept in context adds 20,000 cumulative input tokens across a 20-turn session (before prompt caching). Overweight skills also risk silent truncation after context compaction when agents only retain the top portion of a long skill file.
2. **Public skills carry real security and license risks.** In Snyk's *ToxicSkills* audit of 3,984 public skills, **36.82%** contained security flaws and **13.4%** had critical issues (including prompt injection, credential exfiltration, and unsafe shell piping). Separately, many public repositories omit a `LICENSE` file and remain under default copyright.
3. **Cross-harness syntax breaks portability.** Skills written specifically for one tool often rely on harness-specific frontmatter keys, argument placeholders, or proprietary tool names that fail validation or silently fail to load in other agents.

### Modeled Token Overhead Reduction (20-Turn Session)

*Modeled input-replay estimate assuming a 445K base conversation (8K system overhead + 1.5K growth/turn, before prompt caching), comparing a bloated multi-stack skill pack against an adapted project skill:*

| Skill Configuration | Static Footprint | 20-Turn Skill Overhead | Reduction vs. Raw Pack |
| --- | --- | --- | --- |
| **Raw multi-stack skill pack** | ~3,750 meta + ~6,500 body | ~192,000 tokens | Baseline |
| **Adapted project skill** | ~300 meta + ~1,200 body + script stdout | ~31,200 tokens | **-83.8%** |
| **Adapted + manual / forked isolation** *(where supported)* | On-demand isolated run | ~14,600 tokens | **-92.4%** |

## How It Compares to Existing Tools

| Tool | Primary Focus | Gap Filled by `yest-skill-adapter` |
| --- | --- | --- |
| `npx skills add` / `skylls` | Installs and symlinks skills across agent directories | Installs skills verbatim without security gating, license checks, or stack-specific pruning |
| Anthropic `skill-creator` | Creates brand-new skills from scratch with evals | Focused on greenfield authoring rather than ingesting, auditing, and shrinking third-party skills |
| `skill-doctor` | Passive schema linting and quality checks | Audits passively instead of compiling a bloated skill into a lean, cross-harness variant |
| **`yest-skill-adapter`** | **Audit + License Gate + Stack Distillation + Cross-Harness Compiler** | **End-to-end safe adoption with deterministic Before/After Token Scorecards** |

## The 7-Phase Pipeline

1. **Intake & Untrusted Source Isolation:** Accepts a local folder or Git URL (asks confirmation before shallow-cloning), pins the exact `source_commit`, and never executes commands or scripts inside the source skill.
2. **Static Security Gate (`scripts/audit_source.py`):** Scans source files before the agent reads them, flagging credential/env exfiltration, remote piped execution, shell obfuscation, prompt injection, and over-privileged `allowed-tools`.
3. **3-Color License Gate (`references/license-matrix.md`):** Green (`MIT`/`BSD`/`Apache-2.0`/`CC-BY`) proceeds with automatic `ATTRIBUTION.md`; Yellow (`GPL`/`AGPL`/`CC-BY-SA`/`CC-BY-NC`) asks for private vs. public/commercial confirmation; Red (`No License`/`CC-BY-ND`) hard-stops without copying or AI-paraphrasing.
4. **Target Context Profiling (`scripts/profile_target.py`):** Fingerprints your project or app subfolder (`package.json`, `pyproject.toml`, `go.mod`, `Cargo.toml`, `tsconfig.json`, `AGENTS.md`, `CLAUDE.md`) or reads `~/.agents/personal-style.md` for global personal skills.
5. **5-Lever Token Distillation:** Compresses metadata with `DO NOT trigger for:` boundaries, enforces 3-layer progressive disclosure (links at most 1 level deep), offloads mechanical checks to `scripts/`, prunes unused languages/frameworks and textbook basics, and applies optional harness isolation only when requested.
6. **Cross-Harness Compilation (`references/harness-specs.md`):** Emits clean 6-field `agentskills.io` frontmatter for Antigravity, Codex, Cursor, VS Code, and web uploads (with an optional local Claude Code overlay), strips harness-locked syntax, and pins provenance metadata.
7. **Validation, Scorecard & 3 Mini-Evals (`scripts/validate_output.py`):** Verifies schema, link depth, and syntax portability, prints a deterministic Before/After Token Scorecard, and generates 3 quick test prompts (positive trigger, negative trigger, and functional check).

## Install

### Universal CLI (recommended)

```bash
npx skills add billy-a/yest-skill-adapter
```

### Manual Install by Agent

Clone or download this repository into your agent's skills directory:

| Agent | Workspace Path | Global Path |
| --- | --- | --- |
| **Antigravity (`agy`) / Universal** | `.agents/skills/yest-skill-adapter/` | `~/.agents/skills/yest-skill-adapter/` |
| **Claude Code** | `.claude/skills/yest-skill-adapter/` | `~/.claude/skills/yest-skill-adapter/` |
| **Cursor** | `.cursor/skills/yest-skill-adapter/` | `~/.cursor/skills/yest-skill-adapter/` |
| **OpenAI Codex** | `.agents/skills/yest-skill-adapter/` | `~/.agents/skills/yest-skill-adapter/` |
| **Other Agents** | Point your agent to `SKILL.md` | Paste or reference `SKILL.md` |

## Usage

Use plain prompts when adopting, shrinking, porting, or auditing an external skill:

- Adapt an external skill to your project:
  > "Use `yest-skill-adapter` on `./vendor/some-skill` and tailor it for this TypeScript app."
- Shrink an existing bloated skill:
  > "Shrink `.agents/skills/my-heavy-skill` under 1,200 body tokens without losing its core guardrails."
- Port a skill across agent harnesses:
  > "Port `.claude/skills/release-notes` to universal `agentskills.io` format for Antigravity and Cursor."
- Read-only pre-adoption check:
  > "Audit `./downloads/third-party-skill` for security, license compliance, and token footprint without writing files."

See [`examples.md`](./examples.md) for three full walkthroughs.

## Local Helper Scripts (Zero Dependencies)

`scripts/` uses only the Python 3.10+ standard library (no `pip install`, no network calls, and no execution of source skill files). When an agent runs these scripts, only compact JSON/text stdout enters context, keeping token overhead minimal. If Python 3.10+ is unavailable, `SKILL.md` falls back cleanly to manual read-only checks.

```bash
python scripts/audit_source.py "<source_dir>"
python scripts/profile_target.py "<target_dir>"
python scripts/validate_output.py "<source_dir>" "<output_dir>" --target universal --budget balanced
```

## Files

```text
yest-skill-adapter/
├── SKILL.md                           # Lean 7-phase orchestrator (<130 lines)
├── README.md                          # Overview, modeled token savings, security data, install guide
├── examples.md                        # Walkthroughs (multi-stack adapt, license hard stop, cross-harness port)
├── LICENSE                            # MIT License
├── scripts/                           # Zero-dependency Python 3.10+ stdlib helpers
│   ├── audit_source.py                # Static security scan, license detection, commit SHA, token baseline
│   ├── profile_target.py              # Stack fingerprinting, harness detection, personal-style check
│   └── validate_output.py             # Schema & portability linter, link depth check, Token Diff Scorecard
├── references/                        # Loaded on demand to keep context small
│   ├── license-matrix.md              # Green / Yellow / Red decision matrix & attribution skeleton
│   └── harness-specs.md               # Cross-harness paths, frontmatter rules & syntax cleanup checklist
└── assets/                            # Optional starter templates
    └── personal-style.template.md     # Compact starter template for ~/.agents/personal-style.md
```

## License

MIT © [Billy](https://github.com/billy-a)
