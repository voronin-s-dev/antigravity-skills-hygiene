---
name: antigravity-skills-hygiene
description: "Audit and reorganize Google Antigravity skills, plugins, and MCP configs into a 3-tier Core/Library/Archive layout to cut token bloat, eliminate duplicate globals, fix silent budget drops, and protect git repos. Use when skills exceed the 20,000-token budget or when setting up skill hygiene."
---

# Antigravity Skills Hygiene

Run a safe, zero-loss audit and 3-tier reorganization of skills, plugins, and MCP servers in Google Antigravity.

## Core Principles

1. **Audit first, never edit without approval.** Show the user exact counts, duplicates, and the proposed tier mapping before moving or deleting anything.
2. **Always back up first.** Copy `~/.gemini/config/skills/`, `~/.agents/skills/` (if present), `mcp_config.json`, `config.json`, and `skills.json` into `~/.gemini/config/backups/pre-reorg-YYYY-MM-DD/`.
3. **Never print secrets.** Never echo `headers`, `Authorization`, API keys, or tokens from `mcp_config.json`.
4. **Use real directories on Windows.** Antigravity's scanner skips Windows NTFS junctions/reparse points in `.agents/skills/` and `.agents/plugins/`, and project-level `skills.json` / `plugins.json` with `~/` or drive-letter paths may not load reliably in all versions.
5. **Keep MCP servers global.** Workspace `.agents/plugins/` does not reliably mount `mcp_config.json`. Put MCP servers in `~/.gemini/config/mcp_config.json` or globally toggled plugins.

## Target 3-Tier Layout

- `~/.gemini/config/skills/` — **Global Core** (≤ 22 universal skills loaded everywhere: debugging, TDD, planning, verification, memory, anti-slop, security, find-skills).
- `~/.gemini/config/skills-library/` — **Shared Library** (single source of truth for domain skills, NOT auto-scanned). Copy needed skills into `<project>/.agents/skills/<name>/` as real directories.
- `~/.gemini/config/.skills-disabled/` — **Archive** (unused or unrelated skills; zero token cost).

## Workflow

### Phase 1: Read-only Audit
Run the bundled `scripts/audit_skills.py` (or equivalent Python inspection):
1. Count skills in `~/.gemini/config/skills/`, `~/.agents/skills/`, built-in skills, and plugin skills.
2. Identify byte-for-byte duplicates vs differing copies between `~/.agents/skills/` and `~/.gemini/config/skills/`.
3. Rank the top 15 longest `SKILL.md` descriptions (note: Cyrillic text costs ~2–3× more tokens than English).
4. List existing local skills in every active project's `.agents/skills/`.
5. List MCP server names (without secrets!) and plugin names from `config.json`.
6. Check for auto-update scripts/sidecars (e.g., `npx skills update -g -y`) that could repopulate `~/.agents/skills/`.
7. Check Git repos for untracked `.agents/skills/` entries.

Ask the user:
- Does any other coding agent read `~/.agents/skills/`?
- Which projects are active?
- Which plugins are needed daily vs on demand?

### Phase 2: Propose Plan
Present a concise table mapping every unique skill to **Core**, **Library**, or **Archive** (assert total matches 100% of unique skills), plus per-project copy lists and bloated descriptions to trim. Wait for approval.

### Phase 3: Execute Safely
1. Create a dated backup in `~/.gemini/config/backups/`.
2. Move Core (≤ 22), Library, and Archive skills; rescue unique skills from `~/.agents/skills/` and remove verified byte-for-byte duplicates only if no other agent uses `~/.agents/skills/`.
3. Copy needed Library skills into each active project's `.agents/skills/` as **real directories** (skip skills that already exist locally in the project).
4. In Git projects, append `.agents/skills/` to `.git/info/exclude` (do not modify tracked `.gitignore` unless asked).
5. Compress `SKILL.md` `description` fields longer than 350 chars to concise English trigger sentences (use JSON-escaped double quotes and verify YAML validity with `yaml.safe_load`; never alter the skill body or hooks).
6. Add the ASD-STE100 `Skill and Tool Installation Protocol` to `~/.gemini/config/GEMINI.md` (if requested) and update any weekly sync script so it never blindly dumps globals back into `~/.agents/skills/`.

### Phase 4: Verify Real Behavior
1. Verify `core + library + archive == original unique count` and `~/.agents/skills/` has 0 duplicates.
2. Verify every copied project skill directory has a `SKILL.md` (flag any pre-existing broken folders).
3. Ask the user to restart Antigravity, check **Settings → Projects → <project> → Plugins** for real MCP token weights and dropped-skill warnings (0 expected), and confirm in a **new project chat** that a domain skill (not just Core) is active.
4. Remind the user where the backup lives for rollback.
