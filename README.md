# Yest Skill Adapter

Audit third-party Agent Skills for security and license compliance, then distill and compile them into lean, portable skills tailored to your project stack, personal style, and target coding agent. Built for developers on **limited usage quotas** who want the craft of community skills without burning through rolling 5-hour or weekly limits.

## Why Adapt Instead of Installing Raw?

Most community skills are written as monolithic multi-stack guides covering many languages and frameworks at once. Installing them verbatim creates four practical problems, especially on limited usage plans:

1. **Input-token replay multiplies every static token by your session length.** Coding agents resend your system prompt, active skill metadata, and loaded `SKILL.md` instructions on every turn. Every **1,000 static tokens** kept in context costs **20,000 cumulative input tokens** across a 20-turn session (before prompt caching) — and running 2–3 parallel sessions accelerates rolling 5-hour and weekly limits even faster.
2. **Overweight skills silently lose rules during compaction.** When long sessions compress context, agents cap startup skill-list budgets (for example, ~1% of the context window and ~1,536 chars per skill entry in Claude Code) and keep only the first ~5,000 tokens per skill after compaction. Bloated skills risk silently dropping critical guardrails near the bottom of the file.
3. **Public skills carry real security and copyright risks.** In Snyk's *ToxicSkills* audit of 3,984 public skills, **36.82%** contained security flaws and **13.4%** had critical issues (prompt injection, credential/env exfiltration, obfuscated shell payloads, and remote piped execution). Separately, a public GitHub repo without a `LICENSE` file remains under default exclusive copyright (Berne Convention), not open source.
4. **Cross-harness syntax breaks portability.** Skills written for one agent often include harness-specific frontmatter keys, argument placeholders, or proprietary tool names that trigger schema errors or silently fail to load in another agent.

## Measured Benchmarks & Modeled 20-Turn Impact

![Before vs. After Static SKILL.md Token Footprint](./assets/benchmark-chart.svg)

### Verified Unspoiled Runs (`validate_output.py`, zero-hint 1-sentence prompts, default `balanced` budget)

| Scenario | Source Skill | Gate Result | Before (`SKILL.md`) | After (`SKILL.md`) | Reduction | Modeled 20-Turn Delta* |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| **Multi-archetype UI → SaaS dashboard** | [`billy-a/yest-skill-ui-blueprint`](https://github.com/billy-a/yest-skill-ui-blueprint) (`MIT`) | `PASS` + `GREEN` | `3,876` tok | **`1,291` tok** + `check_ui_tokens.py` | **`-66.7%`** | `77,520` → **`25,820`** (`-51,700`) |
| **Bilingual writer → English SDK (`claude-code`)** | [`billy-a/yest-skill-humanizer`](https://github.com/billy-a/yest-skill-humanizer) (`MIT`) | `PASS` + `GREEN` | `1,485` tok | **`582` tok** | **`-60.8%`** | `29,700` → **`11,640`** (`-18,060`) |
| **6-stack dev suite → Fastify TS API (`universal`)** | `polyglot-engineering-suite` (`MIT`) | `WARN` → `PASS` + `GREEN` | `1,201` tok | **`533` tok** + `check_src_hygiene.py` | **`-55.6%`** | `24,020` → **`10,660`** (`-13,360`) |
| **Unlicensed local skill (safety check)** | Local skill with no `LICENSE` | `PASS` + **`RED` STOP** | `1,794` tok | **Hard stop (`0` files written)** | Blocked | — |

**Sample prompt used for the unspoiled runs (no skill name, budget, or harness hints):**

```text
Adapt "<source-skill-path>" for my project at "<target-project-path>".
```

Each fresh subagent auto-triggered `yest-skill-adapter`, ran `audit_source.py` and `profile_target.py`, discovered the target stack and harness from project files (`package.json`, `DESIGN.md`, `CLAUDE.md`, `.agents/skills/` or `.claude/skills/`), pruned unused rules, offloaded deterministic checks to `scripts/` where helpful, and verified output with `validate_output.py`.

### Modeled Large Skill Pack & ECC Profile Reference (20-Turn Session)

![20-Turn Cumulative Input-Token Replay: ECC Profiles vs. Adapted Skills](./assets/replay-20turn-chart.svg)

*Modeled input-replay estimate assuming a 445K base conversation (8K system overhead + 1.5K growth/turn, before prompt caching). ECC v1.9+ profile footprints reflect community Dev.to benchmark estimates:*

| Skill Configuration | Static Footprint | 20-Turn Skill Overhead* | Total 20-Turn Input* | Reduction |
| --- | --- | ---: | ---: | ---: |
| **ECC Full profile** *(community v1.9+ est.)* | ~100,000 tokens | +2,000,000 tokens | ~2.44M | — |
| **ECC Developer profile** *(community v1.9+ est.)* | ~50,000 tokens | +1,000,000 tokens | ~1.45M | — |
| **ECC Core profile** *(community v1.9+ est.)* | ~20,000 tokens | +400,000 tokens | ~845K | — |
| **Raw multi-stack skill pack** | ~3,750 meta + ~6,500 body | +192,000 tokens | ~637K | Raw baseline |
| **Adapted project skill** | ~300 meta + ~1,200 body + script stdout | +31,200 tokens | ~476K | **-83.8% vs. Raw / -98.4% vs. ECC Full** |
| **Adapted + manual / forked isolation** *(where supported)* | On-demand isolated run | +14,600 tokens | ~460K | **-92.4% vs. Raw** |

*\*All 20-turn figures are modeled input-replay estimates (`20 × static tokens`) before prompt caching.*

## The 5 Token Engineering Levers

Instead of asking an LLM to naively "summarize this file" (which often drops key guardrails), `yest-skill-adapter` cuts context structurally using five architectural levers:

| Lever | What Changes | Token Impact |
| --- | --- | --- |
| **1. Metadata Compression & Negative Triggers** | Compresses `description` to `40–80` third-person tokens with concrete triggers and explicit `DO NOT trigger for:` clauses | Prevents false activations from burning quota on unrelated turns |
| **2. 3-Layer Progressive Disclosure** | Keeps `SKILL.md` under budget (`<=800` strict / `<=1,500` balanced, `<500` lines) and moves deep tables/edge cases to `references/` at max 1-level link depth | Unopened reference files consume **0 context tokens** |
| **3. Deterministic Script Offloading** | Moves repeatable regex, lint, formatting, or secret-scan checks out of prose into local scripts in `scripts/` | Script source code consumes **0 context tokens** — only compact stdout enters context |
| **4. Stack Pruning & Degrees of Freedom** | Strips every language/framework absent from your target profile plus textbook basics modern models already know; keeps strict steps only for fragile actions | Cuts 50–80% of dead weight while preserving project-critical rules |
| **5. Optional Harness Isolation** | Adds `disable-model-invocation: true` (0 startup listing tokens) or `context: fork` only when compiling explicitly for local harnesses that support them | Keeps rare or heavy workflows out of persistent conversation history |

## The 7-Phase Pipeline

```mermaid
flowchart TD
    SRC["Third-Party Skill (Local Folder or Git URL)"] --> P1["Phase 1: Intake & Source Isolation (Pin Commit SHA, Zero Execution)"]
    P1 --> P2["Phase 2: Static Security Gate (scripts/audit_source.py)"]
    P2 -->|"HIGH / CRITICAL"| BLK["Hard Block (Optional Quarantine Mode)"]
    P2 -->|"PASS / WARN"| P3["Phase 3: 3-Color License Gate"]
    P3 -->|"No License / NoDerivatives"| RED["Hard Stop (No Copy or AI Paraphrase)"]
    P3 -->|"Copyleft / Non-Commercial"| YEL["Confirm Private vs. Public/Commercial"]
    YEL -->|"Approved"| P4
    P3 -->|"MIT / BSD / Apache-2.0 / CC-BY"| P4["Phase 4: Target Profiling (scripts/profile_target.py)"]
    P4 --> P5["Phase 5: Isolated Read & 5-Lever Token Distillation"]
    P5 --> P6["Phase 6: Cross-Harness Compiler (agentskills.io + Attribution)"]
    P6 --> H1["Antigravity & Codex (.agents/skills/)"]
    P6 --> H2["Claude Code (.claude/skills/)"]
    P6 --> H3["Cursor & Universal"]
    H1 & H2 & H3 --> P7["Phase 7: Token Scorecard & 3 Mini-Evals (scripts/validate_output.py)"]
```

1. **Intake & Untrusted Source Isolation:** Accepts a local folder or Git URL (asks confirmation before shallow-cloning), pins the exact `source_commit`, and never executes commands or scripts inside the source skill.
2. **Static Security Gate (`scripts/audit_source.py`):** Scans source files before the agent reads them, flagging credential/env exfiltration, remote piped execution, shell obfuscation, prompt injection, and over-privileged `allowed-tools`.
3. **3-Color License Gate (`references/license-matrix.md`):** Evaluates license obligations before rewriting and blocks unlicensed or NoDerivatives sources automatically.
4. **Target Context Profiling (`scripts/profile_target.py`):** Fingerprints your project or app subfolder (`package.json`, `pyproject.toml`, `go.mod`, `Cargo.toml`, `tsconfig.json`, `AGENTS.md`, `CLAUDE.md`) or reads `~/.agents/personal-style.md` for global personal skills.
5. **5-Lever Token Distillation:** Maps core rules and guardrails, then applies the five token engineering levers above without dropping critical safety constraints.
6. **Cross-Harness Compilation (`references/harness-specs.md`):** Emits clean 6-field `agentskills.io` frontmatter (or local Claude Code overlay when requested), strips harness-locked syntax, pins provenance metadata, and writes `ATTRIBUTION.md`.
7. **Validation, Scorecard & 3 Mini-Evals (`scripts/validate_output.py`):** Verifies schema, link depth, and syntax portability, prints a deterministic Before/After Token Scorecard, and outputs 3 quick test prompts (positive trigger, negative trigger, and functional check).

## Safety, Updatability & Portability Built In

### Updatable Adapted Skills (`update` Mode + `.adapter-lock.json`)

Adapting a skill once should not lock you out of upstream bug fixes or security improvements. Every adapted skill stores a lightweight `.adapter-lock.json` in its skill folder (**0 context tokens** on normal runs because agents never load it into skill instructions):

- **Pin upstream provenance:** Records `source.version` (Git tag or `metadata.version`), `source.commit`, `source.license`, `source.digest_sha256`, and per-file `file_hashes`, plus `source_version` alongside `source_commit` in `SKILL.md` frontmatter.
- **Supply-chain re-audit before merge:** `update` mode always runs `scripts/audit_source.py` on the new upstream version **before** reading or merging changes. Any newly introduced `HIGH`/`CRITICAL` threat or `RED` license hard-blocks immediately with zero local edits.
- **Delta-only merge (`pruned_focus` aware):** `scripts/check_update.py` diffs upstream files against the lockfile so the agent merges only changes relevant to your `kept_focus` / `detected_stack` and skips noise added to `pruned_focus` stacks.
- **Local customization preservation:** Compares your current adapted folder digest against `adaptation.output_digest_sha256` (`local_edits_detected: true|false`) so hand-edited team rules and custom scripts are preserved instead of overwritten. Legacy v1.0.0 adapted skills without a lockfile fall back cleanly to `SKILL.md` frontmatter (`NO_LOCKFILE_LEGACY`).

### 3-Color License Gate

| Gate | Licenses | Behavior |
| --- | --- | --- |
| **Green** | `MIT`, `BSD`, `ISC`, `Apache-2.0`, `CC-BY`, `Unlicense`, `CC0` | Proceeds automatically and writes `ATTRIBUTION.md` preserving original copyright notices (plus `NOTICE` + change summary for `Apache-2.0`). |
| **Yellow** | `GPL`, `AGPL`, `LGPL`, `CC-BY-SA`, `CC-BY-NC` | Pauses to confirm whether output stays strictly local/private or will be committed to a public/commercial repo (blocks `CC-BY-NC` on commercial repos). |
| **Red** | `No License`, `CC-BY-ND`, `CC-BY-NC-ND` | **Hard Stop.** Never copies or AI-paraphrases unlicensed text; suggests requesting a license upstream, picking a permissive alternative, or starting fresh from your own requirements. |

### Cross-Harness Gotchas Fixed Automatically

| Target Harness | Workspace Path | What the Compiler Enforces |
| --- | --- | --- |
| **Universal / Antigravity** | `.agents/skills/<name>/` | Pure 6-field `agentskills.io` frontmatter; strips `$ARGUMENTS`, Claude `Task tool` / `TodoWrite`, extended keys, and `"You are"` / `"PROACTIVELY"` openers. |
| **Claude Code** | `.claude/skills/<name>/` | Supports optional local overlay keys (`disable-model-invocation`, `context: fork`, `argument-hint`) only when `--target claude-code` is selected. |
| **OpenAI Codex** | `.agents/skills/<name>/` | Clean 6-field frontmatter, 1-level relative links, and concise startup metadata. |
| **Cursor / VS Code** | `.agents/skills/<name>/` | Portable `.agents/skills/` layout with strict schema validation and zero proprietary tool assumptions. |

## How It Compares to Existing Tools

| Tool | Primary Focus | Gap Filled by `yest-skill-adapter` |
| --- | --- | --- |
| `npx skills add` / `skylls` | Installs and symlinks skills across agent directories | Installs skills verbatim without security gating, license checks, or stack-specific pruning |
| Anthropic `skill-creator` | Creates brand-new skills from scratch with evals | Focused on greenfield authoring rather than ingesting, auditing, and shrinking third-party skills |
| `skill-doctor` | Passive schema linting and quality checks | Audits passively instead of compiling a bloated skill into a lean, cross-harness variant |
| **`yest-skill-adapter`** | **Audit + License Gate + Stack Distillation + Cross-Harness Compiler** | **End-to-end safe adoption with deterministic Before/After Token Scorecards** |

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

Use plain prompts when adopting, updating, shrinking, porting, or auditing an external skill:

- Adapt an external skill to your project:
  > "Use `yest-skill-adapter` on `./vendor/some-skill` and tailor it for this TypeScript app."
- Safely update an adapted skill from a newer upstream version:
  > "Update `.agents/skills/my-adapted-skill` from the latest upstream copy at `./vendor/some-skill`."
- Shrink an existing bloated skill:
  > "Shrink `.agents/skills/my-heavy-skill` under 1,200 body tokens without losing its core guardrails."
- Port a skill across agent harnesses:
  > "Port `.claude/skills/release-notes` to universal `agentskills.io` format for Antigravity and Cursor."
- Read-only pre-adoption check:
  > "Audit `./downloads/third-party-skill` for security, license compliance, and token footprint without writing files."

See [`examples.md`](./examples.md) for four full walkthroughs.

## Local Helper Scripts (Zero Dependencies)

`scripts/` uses only the Python 3.10+ standard library (no `pip install`, no network calls, no subprocesses, and no execution of source skill files). When an agent runs these scripts, only compact JSON stdout enters context, keeping token overhead minimal. If Python 3.10+ is unavailable, `SKILL.md` falls back cleanly to manual read-only checks.

```bash
python scripts/audit_source.py "<source_dir>" --hashes
python scripts/profile_target.py "<target_dir>"
python scripts/check_update.py "<adapted_skill_dir>" "<latest_source_dir>"
python scripts/validate_output.py "<source_dir>" "<output_dir>" --target universal --budget balanced
```

## Files

```text
yest-skill-adapter/
├── SKILL.md                           # Lean 7-phase + update orchestrator (<105 lines)
├── README.md                          # Overview, benchmarks, 5 levers, pipeline diagram, install guide
├── examples.md                        # Walkthroughs (adapt, license hard stop, port, safe update)
├── LICENSE                            # MIT License
├── scripts/                           # Zero-dependency Python 3.10+ stdlib helpers
│   ├── _common.py                     # Shared read-only frontmatter, Git ref/tag, and SHA-256 helpers
│   ├── audit_source.py                # Static security scan, license detection, version/commit, SHA-256 hashes
│   ├── profile_target.py              # Stack fingerprinting, harness detection, personal-style check
│   ├── check_update.py                # Read-only lockfile diff, legacy fallback & local-edit detector
│   └── validate_output.py             # Schema & portability linter, lockfile/digest check, Token Scorecard
├── references/                        # Loaded on demand to keep context small
│   ├── update-workflow.md             # .adapter-lock.json v1 schema & 6-step safe update workflow
│   ├── license-matrix.md              # Green / Yellow / Red decision matrix & attribution skeleton
│   └── harness-specs.md               # Cross-harness paths, frontmatter rules & syntax cleanup checklist
└── assets/                            # Starter templates & README graphics
    ├── personal-style.template.md     # Compact starter template for ~/.agents/personal-style.md
    ├── benchmark-chart.svg            # Static Before vs. After unspoiled benchmark chart
    └── replay-20turn-chart.svg        # 20-turn input-token replay chart (ECC profiles vs. adapted skills)
```

## More Yest Skills

- [yest-skill-ui-blueprint](https://github.com/billy-a/yest-skill-ui-blueprint): Research-first per-app UI/UX blueprints (`DESIGN.md` + `tokens.css`) with anti-slop and Baseline web guardrails.
- [yest-skill-humanizer](https://github.com/billy-a/yest-skill-humanizer): 7-rule bilingual (Bahasa Indonesia + English) prose and social-copy humanizer that preserves every fact verbatim.

## License

MIT © [Billy](https://github.com/billy-a)
