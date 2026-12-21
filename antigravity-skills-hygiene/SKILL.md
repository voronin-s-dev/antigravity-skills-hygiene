---
name: antigravity-skills-hygiene
description: "Audit and reorganize Google Antigravity skills, plugins, and MCP configs into a 3-tier Core/Library/Archive layout using real transcript usage data to cut token bloat without dropping needed skills. Use when hitting the 20,000-token budget limit or setting up skill hygiene."
---

# Antigravity Skills Hygiene

Run a safe, **evidence-based**, zero-loss audit and 3-tier reorganization of skills, plugins, and MCP servers in Google Antigravity.

## Core Principles

1. **Evidence before categorization.** NEVER sort skills by folder name alone. Always scan real `read_file` calls on `SKILL.md` across `~/.gemini/antigravity/brain/*/.system_generated/logs/transcript.jsonl`, check `graphify-out/`, and scan `AGENTS.md`/`GEMINI.md`/`CLAUDE.md` for referenced skills.
2. **Audit first, never edit without approval.** Show exact counts, duplicates, real usage stats, and the proposed tier mapping before moving or deleting anything.
3. **Always back up first.** Copy `~/.gemini/config/skills/`, `~/.agents/skills/` (if present), `mcp_config.json`, `config.json`, and `skills.json` into `~/.gemini/config/backups/pre-reorg-YYYY-MM-DD/`.
4. **Never print secrets.** Never echo `headers`, `Authorization`, API keys, or tokens from `mcp_config.json`.
5. **Protect bootstrap & high-frequency skills.** Never archive or demote genuinely universal cross-project skills (such as `aar`, `using-superpowers`, `memory-discipline`, `grill-me`, `antislop-copywriting`, `self-improve`) without checking real usage counts and reading `SKILL.md` first.
6. **Avoid Core bloat.** High usage in ONE project does NOT make a skill universal. Keep project-specific tools (such as `playwright-cli`, `graphify`, `wordpress-pro`) in `skills-library/` and copy them only into the projects that actually need them (e.g., `graphify` only where `graphify-out/` exists).
7. **Use real directories on Windows.** Antigravity skips Windows NTFS junctions/reparse points in `.agents/skills/` and `.agents/plugins/`, and project-level `skills.json`/`plugins.json` may not load reliably in all versions.
8. **Keep MCP servers global.** Workspace `.agents/plugins/` does not reliably mount `mcp_config.json`. Register MCP servers in `~/.gemini/config/mcp_config.json` or globally toggled plugins.
9. **Preserve differing project copies.** When removing redundant project copies of Core skills, compare `SKILL.md` bytes first and keep customized project forks untouched.

## Target 3-Tier Layout

- `~/.gemini/config/skills/` — **Global Core** (≤ 30 skills, ~1.8–2.2k tokens: genuinely universal workflows, debugging, TDD, planning, memory, anti-slop, self-improvement, security, find-skills).
- `~/.gemini/config/skills-library/` — **Shared Library** (single source of truth for domain and subset-of-projects skills, NOT auto-scanned). Copy needed skills into `<project>/.agents/skills/<name>/` as real directories.
- `~/.gemini/config/.skills-disabled/` — **Archive** (truly unused or unrelated skills; zero token cost).

## Workflow

### Phase 1: Evidence-Based Read-Only Audit
Run the bundled `scripts/audit_skills.py --projects-dir <path>`:
1. Count skills in `~/.gemini/config/skills/`, `~/.agents/skills/`, built-in skills, and plugin skills.
2. Identify byte-for-byte duplicates vs differing copies between `~/.agents/skills/` and `~/.gemini/config/skills/`.
3. Rank the top 15 longest `SKILL.md` descriptions (note: Cyrillic text costs ~2–3× more tokens than English).
4. **Review real `read_file(SKILL.md)` usage counts across all transcripts.** Flag any `ARCH` skill with ≥ 1 real read and any `LIB` skill used in ≥ 5 conversations so you can verify whether it is truly cross-project (Core) or single-project (Library).
5. **Check `graphify-out/` and rule files (`AGENTS.md`, `GEMINI.md`, `CLAUDE.md`)** for referenced skills missing from a project. Also read `SKILL.md` for low-count meta/distiller tools (e.g., `self-improve`) before archiving them.
6. List MCP server names (without secrets!) and plugin names from `config.json`.
7. Check for auto-update scripts/sidecars (e.g., `npx skills update -g -y`) that could repopulate `~/.agents/skills/`.
8. Check Git repos for untracked `.agents/skills/` entries.

Ask the user:
- Does any other coding agent read `~/.agents/skills/`?
- Which projects are active?
- Which plugins are needed daily vs on demand?

### Phase 2: Propose Plan
Present a concise table mapping every unique skill to **Core**, **Library**, or **Archive** (grounded in Phase 1 transcript usage, asserting total matches 100% of unique skills), plus per-project copy lists, rule-referenced fixes, and bloated descriptions to trim. Wait for approval.

### Phase 3: Execute Safely
1. Create a dated backup in `~/.gemini/config/backups/`.
2. Move Core (≤ 30), Library, and Archive skills; rescue unique skills from `~/.agents/skills/` and remove verified byte-for-byte duplicates only if no other agent uses `~/.agents/skills/`.
3. Copy needed Library skills into each active project's `.agents/skills/` as **real directories** (do not overwrite differing local copies).
4. Remove redundant project copies of skills promoted to Core **only** when `SKILL.md` matches Core byte-for-byte.
5. In Git projects, append `.agents/skills/` to `.git/info/exclude` (do not modify tracked `.gitignore` unless asked).
6. Compress `SKILL.md` `description` fields longer than 350 chars to concise English trigger sentences (use JSON-escaped double quotes and verify YAML validity with `yaml.safe_load`; never alter the skill body or hooks).
7. Add the ASD-STE100 `Skill and Tool Installation Protocol` to `~/.gemini/config/GEMINI.md` and update any weekly sync script so it never blindly dumps globals back into `~/.agents/skills/`.

### Phase 4: Verify Real Behavior
1. Verify `core + library + archive == original unique count` and `~/.agents/skills/` has 0 duplicates.
2. Re-run `scripts/audit_skills.py --projects-dir <path>` to confirm 0 missing rule-referenced skills and 0 high-usage skills left in `ARCH`.
3. Ask the user to restart Antigravity, check **Settings → Projects → <project> → Plugins** for real MCP token weights and 0 dropped-skill warnings, and confirm in a **new project chat** that both a Core skill (e.g., `/aar`) and a domain skill are active.
4. Remind the user where the backup lives for rollback.
5. **Offer optional ongoing protection (multiple-choice question):** Ask the user if they want to add ongoing hygiene automation so bloat does not creep back:
   - **(Recommended) Install weekly sync/audit script:** Copy `templates/sync_skills_updates.ps1` to `~/.gemini/config/scripts/sync_skills_updates.ps1` with their `-ProjectsRoot` (and optionally schedule it weekly with the user's preferred scheduler/sidecar). Checks `~/.agents/skills/` duplicates, Core ≤ 30 ceiling, bloated descriptions (>350 chars), and syncs newer `skills-library/` updates to matching project `.agents/skills/`.
   - **Manual audit only:** Run `scripts/audit_skills.py --projects-dir <path>` on demand when needed.
   - **Nothing extra:** Rely on the `GEMINI.md` protocol rule alone.
