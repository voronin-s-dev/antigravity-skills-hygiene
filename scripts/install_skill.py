#!/usr/bin/env python3
"""Safe single-command installer for Google Antigravity skills.

Enforces the 3-tier Core / Library / Archive layout without touching ~/.agents/skills/:
- Never creates Windows NTFS junctions or symlinks (always real directories).
- Checks global core ceiling (default: 30 skills).
- Warns on long SKILL.md descriptions (>350 chars) or Cyrillic text (higher token cost).
- Excludes untracked .agents/skills/ via .git/info/exclude inside Git projects.

Examples:
    python install_skill.py ./my-skill --scope core
    python install_skill.py ./my-skill --scope library
    python install_skill.py ./my-skill --scope library --project /path/to/projA --project /path/to/projB
    python install_skill.py ./my-skill --scope archive
    python install_skill.py ./my-skill --scope library --dry-run
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path


def parse_frontmatter(md_path: Path) -> tuple[str | None, str]:
    raw = md_path.read_text(encoding="utf-8", errors="replace")
    m = re.match(r"^---\s*\r?\n(.*?)\r?\n---", raw, re.S)
    if not m:
        return None, ""
    fm = m.group(1)
    nm = re.search(r"^name:\s*(.+)$", fm, re.M)
    name = nm.group(1).strip().strip("\"'") if nm else None
    dm = re.search(r"^description:\s*(.+?)(?=\r?\n[a-zA-Z_-]+:|\Z)", fm, re.S | re.M)
    desc = " ".join(dm.group(1).strip().strip("\"'").split()) if dm else ""
    return name, desc


def copy_real_dir(src: Path, dst: Path, force: bool, dry_run: bool) -> str:
    if dst.exists():
        if not force:
            return f"SKIP (exists, use --force to overwrite): {dst}"
        if not dry_run:
            shutil.rmtree(dst)
    if not dry_run:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src, dst, symlinks=False)
    action = "WOULD COPY" if dry_run else "COPIED"
    return f"{action}: {dst}"


def ensure_git_exclude(project_dir: Path, dry_run: bool) -> str:
    excl = project_dir / ".git" / "info" / "exclude"
    if not excl.parent.is_dir():
        return "not a git repo"
    text = excl.read_text(encoding="utf-8") if excl.exists() else ""
    lines = [line.strip() for line in text.splitlines()]
    if ".agents/skills/" in lines or ".agents/skills" in lines:
        return "already excluded in .git/info/exclude"
    if not dry_run:
        sep = "" if (not text or text.endswith("\n")) else "\n"
        excl.write_text(
            text + sep + "\n# Antigravity copied library skills\n.agents/skills/\n",
            encoding="utf-8",
        )
        return "added .agents/skills/ to .git/info/exclude"
    return "would add .agents/skills/ to .git/info/exclude"


def main() -> int:
    parser = argparse.ArgumentParser(description="Safe Antigravity skill installer")
    parser.add_argument("source", type=Path, help="Path to skill folder containing SKILL.md")
    parser.add_argument(
        "--scope",
        choices=["core", "library", "archive"],
        required=True,
        help="Target tier: core (~/.gemini/config/skills), library (skills-library), or archive (.skills-disabled)",
    )
    parser.add_argument(
        "--project",
        type=Path,
        action="append",
        default=[],
        help="Project root(s) to copy this skill into (.agents/skills/<name>). Repeatable.",
    )
    parser.add_argument("--name", type=str, default=None, help="Override target folder name")
    parser.add_argument("--max-core", type=int, default=30, help="Global core skill limit (default: 30)")
    parser.add_argument("--max-desc", type=int, default=350, help="Description warning threshold (default: 350 chars)")
    parser.add_argument("--force", action="store_true", help="Overwrite existing target folder")
    parser.add_argument("--dry-run", action="store_true", help="Preview actions without modifying disk")
    args = parser.parse_args()

    src = args.source.resolve()
    if not src.is_dir():
        print(f"ERROR: Source directory not found: {src}", file=sys.stderr)
        return 1
    md = src / "SKILL.md"
    if not md.exists():
        md = src / "skill.md"
    if not md.exists():
        print(f"ERROR: No SKILL.md found in {src}", file=sys.stderr)
        return 1

    fm_name, desc = parse_frontmatter(md)
    skill_name = args.name or src.name
    if fm_name and fm_name != skill_name:
        print(f"WARN: frontmatter name '{fm_name}' differs from folder name '{skill_name}'.")
    if not desc:
        print("WARN: SKILL.md has no frontmatter description.")
    else:
        if len(desc) > args.max_desc:
            print(f"WARN: description is {len(desc)} chars (recommended <= {args.max_desc}). Consider trimming.")
        if re.search(r"[\u0400-\u04FF]", desc):
            print("WARN: description contains Cyrillic (uses ~2-3x more tokens than English).")

    home = Path.home()
    gc = home / ".gemini" / "config"
    stray_dir = home / ".agents" / "skills"
    if stray_dir.is_dir():
        stray = [d.name for d in stray_dir.iterdir() if d.is_dir()]
        if stray:
            print(f"WARN: ~/.agents/skills/ is not empty ({len(stray)} dirs) — causes global duplication!")

    tier_map = {
        "core": gc / "skills",
        "library": gc / "skills-library",
        "archive": gc / ".skills-disabled",
    }
    target_root = tier_map[args.scope]
    target_dir = target_root / skill_name

    # Enforce global core ceiling
    if args.scope == "core" and target_root.is_dir():
        existing_core = [d.name for d in target_root.iterdir() if d.is_dir()]
        if skill_name not in existing_core and len(existing_core) >= args.max_core and not args.force:
            print(
                f"ERROR: Global core already has {len(existing_core)} skills (limit: {args.max_core}). "
                f"Use --scope library (recommended) or --force.",
                file=sys.stderr,
            )
            return 2

    print(copy_real_dir(src, target_dir, args.force, args.dry_run))

    # Optional copy into project .agents/skills/ as real directories
    for proj in args.project:
        pdir = proj.resolve()
        if not pdir.is_dir():
            print(f"WARN: Project folder not found, skipped: {pdir}")
            continue
        proj_dst = pdir / ".agents" / "skills" / skill_name
        msg = copy_real_dir(src, proj_dst, args.force, args.dry_run)
        git_msg = ensure_git_exclude(pdir, args.dry_run)
        print(f"  {msg} | git: {git_msg}")

    if args.dry_run:
        print("\nDry run complete — nothing was modified.")
    else:
        print("\nDone. Restart Antigravity (or open a new chat) to load changes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
