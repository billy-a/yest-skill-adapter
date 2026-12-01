# Examples — `yest-skill-adapter`

Four realistic end-to-end walkthroughs showing `adapt` mode, a Red License Gate hard stop, `port` mode, and `update` mode. All repository URLs and names use generic `.example` placeholders.

---

## Example 1: Distilling a Bloated Multi-Stack Reviewer (`adapt` mode)

**User prompt:**
> "Adapt this community skill at `./vendor/universal-code-reviewer` for our Next.js app in `./apps/web`."

### Source Skill (`Before`)
- **Upstream:** `https://github.com/acme-tools.example/universal-code-reviewer` (`commit 7f4a21c`)
- **License:** `MIT`
- **Footprint:** `~380` metadata tokens, `~4,600` body tokens (covers Python, Go, Rust, Docker, and TypeScript/Next.js, plus textbook explanations of Clean Code and manual grep instructions for debug logs and hardcoded API keys)
- **Issues found:**
  - `description` starts with `"PROACTIVELY you are a senior engineer..."` and triggers on almost any code edit.
  - `allowed-tools` requests shell, container, and write tools despite being a review skill.
  - Contains 3,400+ tokens of Python/Go/Rust/Docker rules unused in `./apps/web`.

### Adapter Execution Summary
1. **Phase 1 (Isolation):** Inspected `./vendor/universal-code-reviewer` read-only; no source scripts executed.
2. **Phase 2 (Security Gate):** `python scripts/audit_source.py "./vendor/universal-code-reviewer"` reported 0 `CRITICAL`/`HIGH` threats and 1 `MEDIUM` over-privileged `allowed-tools` warning (shell/container access for a reviewer).
3. **Phase 3 (License Gate):** Detected `MIT` (**Green Gate**). Prepared `ATTRIBUTION.md` with original copyright notice.
4. **Phase 4 (Target Profile):** `python scripts/profile_target.py "./apps/web"` detected `Next.js`, `TypeScript`, `Vitest`, `ESLint`, and `.agents/skills/` workspace convention. Scope set to `app`, budget `balanced` (`<=1,500` body tokens), target `universal`.
5. **Phase 5 & 6 (Distillation & Compilation):**
   - Kept the exact TypeScript/Next.js review rules from the source (Server Action input validation, no explicit `any`, unit test coverage for new utilities) without inventing extra rules.
   - Removed Python, Go, Rust, Docker sections and textbook Clean Code intro.
   - Moved mechanical secret and debug-log pattern checks into `scripts/check_review_hygiene.py`.
   - Rewrote `description` in concise third-person with a `DO NOT trigger for:` clause and trimmed `allowed-tools` to read-only inspection.
   - Pinned `adapted_from`, `source_version`, `source_commit`, `source_license`, `adapted_at`, and `target_harness` in `metadata`, and wrote `.adapter-lock.json` (`0` context tokens on normal runs).

### Compiled Output (`After`) — `nextjs-ts-reviewer` (`SKILL.md`)

```yaml
---
name: nextjs-ts-reviewer
description: >-
  Reviews Next.js and TypeScript pull requests for Server Action input
  validation, strict typing, and Vitest test coverage. Trigger when reviewing
  or auditing TypeScript files in apps/web. DO NOT trigger for CSS styling,
  Markdown docs, or non-TypeScript configuration files.
license: MIT
compatibility: Optional Python 3.10+ for scripts/check_review_hygiene.py.
metadata:
  adapted_from: "https://github.com/acme-tools.example/universal-code-reviewer"
  source_version: "v1.0.0"
  source_commit: "7f4a21c"
  source_license: "MIT"
  adapted_at: "2026-12-01"
  target_harness: "universal"
---
```

```markdown
# Next.js & TypeScript Reviewer

1. Run the local hygiene script first so mechanical checks consume zero code tokens:
   `python scripts/check_review_hygiene.py apps/web/src`
2. Review only the script findings and active diff against the three project rules:
   - Validate all Server Action inputs before mutating state or calling databases.
   - Reject explicit `any` types in application code.
   - Confirm each new utility module has matching Vitest coverage.
3. For App Router caching and boundary edge cases, read `references/app-router-edge-cases.md`.
```

### Phase 7 Scorecard & 3 Mini-Evals
- **Token Scorecard (`validate_output.py`):**
  - Metadata tokens: `380` -> `64` (`-83.2%`)
  - Body tokens: `4,600` -> `490` (`-89.3%`)
  - Modeled 20-turn input-replay overhead (before prompt caching): `~99,600` -> `~11,080` tokens (`-88.9%`)
  - Schema & portability: `PASS` (universal 6-field frontmatter, 0 harness-locked tokens, link depth `<=1`)
- **3 Mini-Evals:**
  - *Positive trigger:* `"Review my new Server Action in apps/web/src/actions/invoice.ts"` -> triggers `nextjs-ts-reviewer`.
  - *Negative trigger:* `"Update the README installation table"` -> stays inactive.
  - *Functional check:* Feed a diff containing an unvalidated Server Action and an explicit `any`; confirm both issues are caught.
- **Verification Disclosure:** Ran `audit_source.py`, `profile_target.py`, and `validate_output.py` locally via Python 3.12; manual spot-check performed on `ATTRIBUTION.md`.

---

## Example 2: Red License Gate Hard Stop (`No License`)

**User prompt:**
> "Grab `https://github.com/random-dev.example/deploy-helper-skill` and shrink it for our company repo."

### Adapter Execution Summary
1. **Phase 1 (Isolation):** Asked user before cloning; shallow-cloned to temp directory at commit `3c9e01b`. Executed zero files.
2. **Phase 2 (Security Gate):** `audit_source.py` found 0 `CRITICAL`/`HIGH` threats.
3. **Phase 3 (License Gate):** `audit_source.py` reported `license: NONE` (**Red Gate** — no `LICENSE` file and no `license` field in `SKILL.md`).
4. **Hard Stop Response:**
   - Stopped immediately before Phase 5 (did not copy, distill, or paraphrase the upstream text).
   - Explained clearly that a public repository with no license remains under default exclusive copyright, and rewriting it through an AI does not grant usage rights.
   - Offered three clean paths:
     1. Open an issue asking the upstream author to add an `MIT` or `Apache-2.0` license.
     2. Choose an existing permissively licensed alternative.
     3. Close this adaptation and author a brand-new deployment skill from scratch using only your team's internal checklist.

---

## Example 3: Cross-Harness Compilation (`port` mode)

**User prompt:**
> "Port `.claude/skills/api-changelog` so it works cleanly in Antigravity, Codex, and Cursor too."

### Source Issues (`Before`)
- Frontmatter contained local Claude-only keys (`disable-model-invocation: true`, `context: fork`, `argument-hint: "<tag>"`).
- Body referenced `$ARGUMENTS` and instructed the agent to invoke the Claude-specific `Task` tool.
- `description` started with `"You are a release engineer..."` and lacked a `DO NOT trigger for:` boundary.

### Compiled Changes (`After`)
- Rewrote output into the universal `api-changelog` directory with strict 6-field `agentskills.io` frontmatter (`name`, `description`, `license`, `compatibility`, `metadata`).
- Replaced `$ARGUMENTS` with `"the git range or release tag provided by the user"` and replaced the `Task` tool mention with `"delegate to a read-only subagent if your environment supports subagents; otherwise inspect directly"`.
- Rewrote `description` in third-person with explicit positive and negative triggers.
- Preserved all original changelog formatting rules and pinned provenance metadata.
- Confirmed `validate_output.py --target universal` returned `PASS` with 0 portability errors.

---

## Example 4: Safe Delta Update (`update` mode)

**User prompt:**
> "Update `.agents/skills/nextjs-ts-reviewer` using the latest upstream source at `./vendor/universal-code-reviewer`."

### Existing Adapted State (`Before Update`)
- `.adapter-lock.json` pins `source.version: "v1.0.0"`, `source.commit: "7f4a21c"`, `kept_focus: ["Next.js", "TypeScript", "Vitest"]`, and `pruned_focus: ["Python", "Go", "Rust", "Docker"]`.
- Since adaptation, the team manually added one local rule to `SKILL.md` (`"Require explicit return types on exported API route handlers"`), so the folder's current SHA-256 differs from `adaptation.output_digest_sha256`.
- Upstream `v1.1.0` (`commit a92d44e`) modified `SKILL.md` with two changes:
  1. Added a new Next.js Server Action CSRF/origin verification check (relevant to `kept_focus`).
  2. Added a new Rust `cargo clippy --deny warnings` section (in `pruned_focus`).

### Adapter Execution Summary
1. **Step U1 (Read-Only Diff & Local-Edit Check):**
   `python scripts/check_update.py ".agents/skills/nextjs-ts-reviewer" "./vendor/universal-code-reviewer"` reported:
   - `status: "UPDATE_AVAILABLE"` (`v1.0.0` -> `v1.1.0`)
   - `upstream_modified: ["SKILL.md"]`, `upstream_added: []`, `upstream_removed: []`
   - `local_edits_detected: true`
2. **Step U2 (Mandatory Supply-Chain Re-Audit):**
   `python scripts/audit_source.py "./vendor/universal-code-reviewer" --hashes` ran **before** reading the modified upstream files:
   - Security gate: `PASS` (0 `CRITICAL`/`HIGH` findings; if upstream `v1.1.0` had injected a remote piped shell command or prompt override, the adapter would hard-block immediately and leave `.agents/skills/nextjs-ts-reviewer` untouched).
   - License gate: `MIT` (**Green**, unchanged).
3. **Step U3 & U4 (Delta Triage & Local Customization Preservation):**
   - Merged the new Next.js Server Action origin verification guardrail into `SKILL.md`.
   - **Skipped** the new Rust `cargo clippy` section because `Rust` is listed in `adaptation.pruned_focus`.
   - **Preserved** the team's custom `"Require explicit return types on exported API route handlers"` rule intact.
4. **Step U5 & U6 (Provenance, Lockfile & Scorecard):**
   - Updated `metadata.source_version` to `"v1.1.0"`, `metadata.source_commit` to `"a92d44e"`, and `metadata.adapted_at`.
   - Ran `validate_output.py`, recorded the new `output_digest_sha256` and upstream `file_hashes` into `.adapter-lock.json`, and re-validated (`PASS`, 0 errors, 0 warnings, body `525` tokens, well under `balanced` `1,500`).

