# Cross-Harness Compilation Specs

Last Verified: `2026-12-01`

Load this reference in Phase 6 before writing compiled skill files so directory layout, YAML frontmatter, and inline syntax work cleanly on the chosen target harness.

## 1. Directory Paths by Harness

| Target Harness | Project (Workspace) Path | Global (Personal) Path | Explicit Trigger |
| --- | --- | --- | --- |
| **Universal (`universal`)** | `.agents/skills/<name>/SKILL.md` | `~/.agents/skills/<name>/SKILL.md` | Slash menu or auto-trigger |
| **Antigravity (`antigravity`)** | `.agents/skills/<name>/SKILL.md` (legacy `.agent/skills/` also recognized) | `~/.agents/skills/<name>/SKILL.md` (or the harness user skills directory configured locally) | `/<name>` or auto-trigger |
| **Claude Code (`claude-code`)** | `.claude/skills/<name>/SKILL.md` | `~/.claude/skills/<name>/SKILL.md` | `/<name>` or auto-trigger |
| **OpenAI Codex (`codex`)** | `.agents/skills/<name>/SKILL.md` | `~/.agents/skills/<name>/SKILL.md` (or `$CODEX_HOME/skills`) | `$<name>` or `/skills` |
| **Cursor / VS Code (`cursor`)** | `.agents/skills/<name>/SKILL.md` (also `.cursor/skills/`, `.github/skills/`) | `~/.agents/skills/<name>/SKILL.md` (or `~/.cursor/skills/`, `~/.copilot/skills/`) | Slash menu in Agent chat |

> Note: `.agents/skills/<name>/` is the most portable workspace path across Antigravity, Codex, Cursor, and VS Code, while local Claude Code reads `.claude/skills/<name>/`.

## 2. Frontmatter Rules (`agentskills.io` Standard vs. Claude Code Overlay)

### Universal 6-Field Standard (`universal`, `antigravity`, `codex`, `cursor`, web uploads)
Use only these 6 standard top-level YAML keys so strict validators and web uploads never throw schema errors:

- `name` (required): lowercase letters, digits, and single hyphens only (`<=64` chars, no leading/trailing hyphen). Avoid vendor trademark names.
- `description` (required): concise third-person summary (`40–80` tokens recommended, `<1024` chars) stating what the skill does, concrete positive triggers, and `DO NOT trigger for:` boundaries.
- `license` (recommended): SPDX identifier (e.g., `MIT`, `Apache-2.0`).
- `compatibility` (optional): short runtime/environment note (e.g., `Requires Python 3.10+`).
- `metadata` (optional): flat key-value map for provenance pinning:
  - `adapted_from`: upstream repository URL or local source label
  - `source_version`: upstream Git tag or `metadata.version` (or `unversioned`)
  - `source_commit`: exact 7–40 char git commit SHA (or `local-untracked`)
  - `source_license`: detected upstream SPDX license
  - `adapted_at`: ISO date (`YYYY-MM-DD`)
  - `target_harness`: compiled target identifier
- `allowed-tools` (optional): least-privilege tool list matching the skill's actual purpose; omit unless needed and never grant shell/container access to a prose-only skill.

### Optional Claude Code Local Overlay (`--target claude-code` only)
Only include these extra keys when compiling specifically for **local Claude Code** (never for universal, Antigravity, Codex, or web upload packages, where unknown keys can fail strict validation):

- `disable-model-invocation: true` — excludes the skill from startup auto-listing (0 startup tokens) for rare, explicit-only, or side-effecting workflows.
- `context: fork` (optionally with `agent: Explore`) — isolates heavy read/research runs in a subagent so intermediate file reads do not bloat the main conversation.
- `argument-hint: "<short usage hint>"` — displays expected slash-command arguments.

## 3. Cross-Harness Syntax Cleanup Checklist

When compiling for `universal`, `antigravity`, `codex`, or `cursor`, clean up harness-specific artifacts from the source skill:

1. **Remove Claude-only argument variables:** Replace `$ARGUMENTS`, `$1`, `$2` with plain instructions (e.g., "the target path or file provided by the user").
2. **Remove vendor-locked tool names:** Replace references to harness-specific tools (such as Claude `Task` tool, `TodoWrite`, or proprietary slash commands) with tool-agnostic actions ("run a subagent if available", "inspect files in read-only mode").
3. **Fix description style:** Strip leading `"You are ..."` persona openers or shouting `"PROACTIVELY"` prefixes; write calm, direct third-person descriptions.
4. **Enforce 1-level link depth:** Every file in `references/`, `assets/`, or `scripts/` referenced by the workflow must be linked directly from `SKILL.md` (avoid chained `SKILL.md -> a.md -> b.md` indirection).
5. **Respect compaction safety:** Keep critical guardrails and workflow steps near the top of `SKILL.md` and well under 500 lines (`<=1500` tokens for `balanced` budget) so long-session compaction never drops essential rules.
