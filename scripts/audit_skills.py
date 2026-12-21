#!/usr/bin/env python3
"""Read-only audit of Google Antigravity skills, plugins, MCP names, and Git hygiene.

Never modifies files and never prints secrets or tokens from MCP configs.
Usage:
    python audit_skills.py
    python audit_skills.py --projects-dir "C:/path/to/projects"
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path
from collections import Counter, defaultdict


def extract_description(skill_dir: Path) -> tuple[str, int]:
    md = skill_dir / "SKILL.md"
    if not md.exists():
        md = skill_dir / "skill.md"
    if not md.exists():
        return ("MISSING", 0)
    text = md.read_text(encoding="utf-8", errors="replace")
    m = re.match(r"^---\s*\r?\n(.*?)\r?\n---", text, re.S)
    if not m:
        return ("NO_FRONTMATTER", 0)
    fm = m.group(1)
    dm = re.search(r"^description:\s*(.+?)(?=\r?\n[a-zA-Z_-]+:|\Z)", fm, re.S | re.M)
    if not dm:
        return ("NO_DESCRIPTION", 0)
    desc = " ".join(dm.group(1).strip().strip("\"'").split())
    return (desc, len(desc))


def list_skill_dirs(root: Path) -> list[Path]:
    if not root.is_dir():
        return []
    return sorted(d for d in root.iterdir() if d.is_dir())


def main() -> None:
    parser = argparse.ArgumentParser(description="Read-only Antigravity skills & MCP audit")
    parser.add_argument(
        "--projects-dir",
        type=Path,
        default=None,
        help="Optional root folder containing project workspaces",
    )
    args = parser.parse_args()

    home = Path.home()
    gc = home / ".gemini" / "config"
    sources = {
        "config/skills": gc / "skills",
        ".agents/skills": home / ".agents" / "skills",
        "config/skills-library": gc / "skills-library",
        "config/.skills-disabled": gc / ".skills-disabled",
        "builtin": home / ".gemini" / "antigravity" / "builtin" / "skills",
    }

    plugins_dir = gc / "plugins"
    if plugins_dir.is_dir():
        for p in sorted(plugins_dir.iterdir()):
            if p.is_dir() and (p / "skills").is_dir():
                sources[f"plugin:{p.name}"] = p / "skills"

    print("=== 1. SKILL COUNTS & DESCRIPTION BUDGET ===")
    by_name: dict[str, list[str]] = {}
    all_descs: list[tuple[int, str, str]] = []
    for label, root in sources.items():
        dirs = list_skill_dirs(root)
        if not dirs and not root.exists():
            continue
        chars = 0
        for d in dirs:
            desc, length = extract_description(d)
            chars += length
            by_name.setdefault(d.name, []).append(label)
            if length > 0 and label not in {"config/skills-library", "config/.skills-disabled"}:
                all_descs.append((length, label, d.name))
        print(f"  {label:30s}: {len(dirs):3d} dirs | {chars:6d} desc chars (~{chars // 4:5d} tok)")

    # Check duplicates specifically between config/skills and .agents/skills
    print("\n=== 2. DUPLICATES (config/skills vs .agents/skills) ===")
    cfg_set = {d.name for d in list_skill_dirs(sources["config/skills"])}
    ag_set = {d.name for d in list_skill_dirs(sources[".agents/skills"])}
    shared = sorted(cfg_set & ag_set)
    only_ag = sorted(ag_set - cfg_set)
    if not shared and not only_ag:
        print("  [OK] No duplicates found (~/.agents/skills is empty or absent).")
    else:
        diff_count = 0
        for name in shared:
            a = sources[".agents/skills"] / name / "SKILL.md"
            c = sources["config/skills"] / name / "SKILL.md"
            if a.exists() and c.exists() and a.read_bytes() != c.read_bytes():
                diff_count += 1
        print(f"  Shared: {len(shared)} (differing SKILL.md: {diff_count})")
        if only_ag:
            print(f"  Unique to ~/.agents/skills ({len(only_ag)}): {', '.join(only_ag)}")

    print("\n=== 3. TOP 15 LONGEST ACTIVE DESCRIPTIONS ===")
    for length, label, name in sorted(all_descs, reverse=True)[:15]:
        flag = "  [!]" if length > 350 else ""
        print(f"  {length:4d} chars | {label:28s} | {name}{flag}")

    print("\n=== 4. GLOBAL MCP SERVERS (NAMES ONLY, NO SECRETS) ===")
    mcp_path = gc / "mcp_config.json"
    if mcp_path.exists():
        data = json.loads(mcp_path.read_text(encoding="utf-8"))
        srvs = list(data.get("mcpServers", {}).keys())
        print(f"  Count: {len(srvs)} -> {srvs}")
    else:
        print("  mcp_config.json not found.")

    print("\n=== 5. GLOBAL PLUGINS (FROM config.json) ===")
    cfg_path = gc / "config.json"
    if cfg_path.exists():
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        plugins = cfg.get("plugins", {})
        enabled = [k for k, v in plugins.items() if v.get("enabled", True)]
        disabled = [k for k, v in plugins.items() if not v.get("enabled", True)]
        print(f"  Enabled ({len(enabled)}): {', '.join(sorted(enabled))}")
        if disabled:
            print(f"  Disabled ({len(disabled)}): {', '.join(sorted(disabled))}")

    # Check sidecars / scripts that might re-run npx skills update
    scripts_dir = gc / "scripts"
    if scripts_dir.is_dir():
        hits = []
        for f in scripts_dir.glob("*"):
            if f.is_file() and f.suffix.lower() in {".ps1", ".sh", ".py", ".bat", ".cmd"}:
                txt = f.read_text(encoding="utf-8", errors="replace")
                if "skills update -g" in txt or "skills add -g" in txt:
                    hits.append(f.name)
        if hits:
            print(f"\n  [!] Scripts running global npx skills commands: {', '.join(hits)}")

    if args.projects_dir and args.projects_dir.is_dir():
        print(f"\n=== 6. PROJECTS AUDIT ({args.projects_dir}) ===")
        for p in sorted(args.projects_dir.iterdir()):
            if not p.is_dir() or p.name.startswith("."):
                continue
            sk_dir = p / ".agents" / "skills"
            dirs = list_skill_dirs(sk_dir)
            if not dirs:
                continue
            missing_md = [
                d.name
                for d in dirs
                if not (d / "SKILL.md").exists() and not (d / "skill.md").exists()
            ]
            untracked = 0
            if (p / ".git").exists():
                r = subprocess.run(
                    ["git", "-C", str(p), "status", "--short", "--", ".agents/skills"],
                    capture_output=True,
                    text=True,
                )
                untracked = sum(
                    1 for line in r.stdout.splitlines() if line.strip().startswith("??")
                )
            notes = []
            if missing_md:
                notes.append(f"missing SKILL.md: {missing_md}")
            if untracked:
                notes.append(f"untracked git entries: {untracked}")
            suffix = f"  [!] {'; '.join(notes)}" if notes else ""
            print(f"  {p.name:28s}: {len(dirs):2d} local skills{suffix}")

        # Check graphify-out/ vs graphify availability
        graph_missing = []
        for p in sorted(args.projects_dir.iterdir()):
            if not p.is_dir() or p.name.startswith("."):
                continue
            if (p / "graphify-out").is_dir():
                in_core = (gc / "skills" / "graphify").is_dir()
                in_proj = (p / ".agents" / "skills" / "graphify").is_dir()
                if not in_core and not in_proj:
                    graph_missing.append(p.name)
        if graph_missing:
            print(f"\n  [!] Projects with graphify-out/ missing graphify skill: {', '.join(graph_missing)}")

        # Check explicit skill references in AGENTS.md / GEMINI.md / CLAUDE.md
        # Exclude builtin and plugin skills (already loaded globally when enabled)
        global_non_user = set()
        for label, root in sources.items():
            if label == "builtin" or label.startswith("plugin:"):
                global_non_user.update(d.name for d in list_skill_dirs(root))
        all_known = set(by_name.keys()) - global_non_user
        rule_gaps = []
        for p in sorted(args.projects_dir.iterdir()):
            if not p.is_dir() or p.name.startswith("."):
                continue
            doc_txt = ""
            for fn in ("AGENTS.md", "GEMINI.md", "CLAUDE.md"):
                fp = p / fn
                if fp.exists():
                    doc_txt += "\n" + fp.read_text(encoding="utf-8", errors="replace")
            if not doc_txt:
                continue
            missing_refs = []
            for s in sorted(all_known):
                if len(s) < 6 or s in {"social", "design", "memory", "lesson", "recall"}:
                    continue
                if re.search(rf"(?<![a-zA-Z0-9_-]){re.escape(s)}(?![a-zA-Z0-9_-])", doc_txt):
                    in_core = (gc / "skills" / s).is_dir()
                    in_proj = (p / ".agents" / "skills" / s).is_dir()
                    if not in_core and not in_proj:
                        missing_refs.append(s)
            if missing_refs:
                rule_gaps.append(f"{p.name}: {', '.join(missing_refs)}")
        if rule_gaps:
            print("\n=== 7. MISSING SKILLS REFERENCED IN PROJECT RULES ===")
            for g in rule_gaps:
                print(f"  [!] {g}")

    # Real read_file(SKILL.md) usage across Antigravity conversation transcripts
    brain_dir = home / ".gemini" / "antigravity" / "brain"
    if brain_dir.is_dir():
        known_skills = set()
        for label in ("config/skills", ".agents/skills", "config/skills-library", "config/.skills-disabled"):
            known_skills.update(d.name for d in list_skill_dirs(sources[label]))
        reads: Counter[str] = Counter()
        convs_read: dict[str, set[str]] = defaultdict(set)
        convs_total = 0
        for tfile in brain_dir.glob("*/.system_generated/logs/transcript.jsonl"):
            convs_total += 1
            cid = tfile.parent.parent.parent.name
            try:
                for line in tfile.open(encoding="utf-8", errors="replace"):
                    if ("SKILL.md" not in line and "skill.md" not in line) or (
                        "read_file" not in line and "view_file" not in line
                    ):
                        continue
                    for m in re.finditer(r"([a-zA-Z0-9._-]+)[\\/]+SKILL\.md", line, re.I):
                        sname = m.group(1)
                        if sname in known_skills:
                            reads[sname] += 1
                            convs_read[sname].add(cid)
            except Exception:
                continue

        print(f"\n=== 8. REAL USAGE (read_file on SKILL.md across {convs_total} transcripts) ===")
        for name, cset in sorted(convs_read.items(), key=lambda kv: (-len(kv[1]), -reads[kv[0]]))[:25]:
            if (gc / "skills" / name).is_dir():
                tier = "CORE"
            elif (gc / "skills-library" / name).is_dir():
                tier = "LIB"
            elif (gc / ".skills-disabled" / name).is_dir():
                tier = "ARCH"
            else:
                tier = "OTHER"
            warn = "  [!] used often — check CORE vs project scope" if tier in {"LIB", "ARCH"} and len(cset) >= 5 else ""
            print(f"  {name:32s} | {tier:5s} | {len(cset):3d} convs | {reads[name]:3d} reads{warn}")

        arch_used = sorted(
            (len(cset), reads[name], name)
            for name, cset in convs_read.items()
            if (gc / ".skills-disabled" / name).is_dir()
        )
        if arch_used:
            print("\n=== 9. ARCHIVED SKILLS WITH REAL READS (VERIFY BEFORE KEEPING DISABLED) ===")
            for cnum, rnum, name in reversed(arch_used):
                print(f"  [!] {name:30s} | {cnum:3d} convs | {rnum:3d} reads")


if __name__ == "__main__":
    main()
