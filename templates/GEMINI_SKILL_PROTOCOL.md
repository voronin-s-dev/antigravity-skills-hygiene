## Skill and Tool Installation Protocol
When the agent installs or updates a skill, plugin, or MCP server, the agent follows these rules:
1. Agent never runs `npx skills add -g` to dump skills into `~/.agents/skills/`.
2. Agent installs universal skills into `~/.gemini/config/skills/`.
3. Agent keeps `~/.gemini/config/skills/` at 22 skills or fewer.
4. Agent stores domain-specific skills in `~/.gemini/config/skills-library/`.
5. Agent copies needed library skills into `<project>/.agents/skills/` as real directories.
6. Agent never uses Windows NTFS junctions for `.agents/skills/` or `.agents/plugins/`.
7. Agent stores unused skills in `~/.gemini/config/.skills-disabled/`.
8. Agent keeps each `SKILL.md` `description` under 350 characters in English.
9. Agent excludes untracked `.agents/skills/` entries via `.git/info/exclude` inside Git projects.
10. Agent registers MCP servers only in `~/.gemini/config/mcp_config.json` or global plugins.
11. Agent warns the user before enabling plugins that add over 500 context tokens.
