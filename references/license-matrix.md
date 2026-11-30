# License Decision Matrix

Last Verified: `2026-11-30`

Load this reference in Phase 3 whenever `audit_source.py` reports a **Yellow** or **Red** license, or a permissive license with specific attribution requirements (such as `Apache-2.0` or `CC-BY`).

> Note: This matrix is practical engineering hygiene for open-source compliance, not formal legal advice. When an organization has legal counsel or custom policies, follow those rules first.

## 3-Color Gate Summary

| Source License | Gate | Private Local Use | Public Repo / Commercial Use | Required Action by `yest-skill-adapter` |
| --- | --- | --- | --- | --- |
| **MIT / BSD-2-Clause / BSD-3-Clause / ISC** | Green | Allowed | Allowed (including closed commercial) | Preserve original copyright notice and license text in `ATTRIBUTION.md` or `LICENSE`. |
| **Apache-2.0** | Green | Allowed | Allowed (includes explicit patent grant) | Preserve original copyright notice, keep upstream `NOTICE` file if present, and list material changes in `ATTRIBUTION.md`. |
| **CC-BY-4.0 / CC-BY-3.0** | Green | Allowed | Allowed (including commercial) | Include author attribution, source link, license link, and note changes without implying endorsement. |
| **Unlicense / CC0-1.0** | Green | Allowed | Allowed | Optional provenance metadata recommended for auditability. |
| **GPL-2.0 / GPL-3.0 / AGPL-3.0 / LGPL** | Yellow | Allowed when strictly internal/undistributed | Requires matching copyleft license if distributed (AGPL also covers networked use) | Confirm scope with the user before writing into any Git-tracked or shared repository; warn clearly about copyleft obligations. |
| **CC-BY-SA** | Yellow | Allowed privately | Requires ShareAlike under the same license if shared | Confirm whether output stays strictly local or will be redistributed under the same ShareAlike terms. |
| **CC-BY-NC / CC-BY-NC-SA** | Yellow-Red | Allowed for non-commercial personal/learning use only | Prohibited for work, freelance, or commercial products | Confirm intent explicitly. Stop immediately if the target repository is commercial or work-related. |
| **CC-BY-ND / CC-BY-NC-ND** | Red | Verbatim unmodified use only (non-commercial for NC-ND) | Adapting/distributing derivatives prohibited | **Hard Stop** on adaptation/rewriting. Offer verbatim use (if allowed) or an alternative licensed skill. |
| **No License / Custom Restrictive** | Red | Exclusive copyright remains with author by default (Berne Convention) | Copying, modifying, or redistributing prohibited | **Hard Stop.** Do not copy or AI-paraphrase the text. Suggest requesting an explicit license upstream, choosing a permissive alternative, or authoring a fresh skill from user requirements alone. |

## Why `No License` and `NoDerivatives` Are Hard Stops

- A public GitHub repository without a `LICENSE` file is **not** open source; default copyright reserves all rights to the author.
- Giving credit alone does not grant permission to copy or modify an unlicensed skill.
- Feeding an unlicensed skill into an LLM and asking it to paraphrase the instructions ("AI clean-room washing") still creates avoidable derivative-work risk. Always stop and offer a clean path instead.

## Minimal `ATTRIBUTION.md` Skeleton (Green Licenses)

```markdown
# Attribution

This skill was adapted from an upstream open-source skill:

- Source: <source_url>
- Source Commit: <commit_sha>
- Original License: <SPDX_ID>
- Adapted On: <YYYY-MM-DD>

## Summary of Changes
- Pruned rules unrelated to <target_stack>.
- Moved bulky reference details to `references/` and deterministic checks to `scripts/`.
- Compiled frontmatter and directory layout for `<target_harness>`.

## Original Copyright & License Notice

<Paste original copyright line(s) and license notice here without alteration.>
```
