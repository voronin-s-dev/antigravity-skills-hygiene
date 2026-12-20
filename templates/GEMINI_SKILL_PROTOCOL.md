## Skill and Tool Installation Protocol
When the agent installs or updates a skill, plugin, or MCP server, the agent follows these rules:
1. Agent never runs `npx skills add -g` to dump skills into `~/.agents/skills/`.
2. Agent installs universal skills into `~/.gemini/config/skills/`.
3. Agent keeps `~/.gemini/config/skills/` at 30 skills or fewer.
4. Agent checks conversation transcripts before moving skills between tiers.
5. Agent stores domain-specific skills in `~/.gemini/config/skills-library/`.
6. Agent copies needed library skills into `<project>/.agents/skills/` as real directories.
7. Agent never uses Windows NTFS junctions for `.agents/skills/` or `.agents/plugins/`.
8. Agent stores unused skills in `~/.gemini/config/.skills-disabled/`.
9. Agent keeps each `SKILL.md` `description` under 350 characters in English.
10. Agent excludes untracked `.agents/skills/` entries via `.git/info/exclude` inside Git projects.
11. Agent registers MCP servers only in `~/.gemini/config/mcp_config.json` or global plugins.
12. Agent warns the user before enabling plugins that add over 500 context tokens.
