#!/usr/bin/env python3
"""Lint SKILL.md files against the Agent Skills spec (agentskills.io) plus local conventions.

Spec rules (as checked by anthropics/skills, skill-creator/scripts/quick_validate.py):
  - frontmatter with `name` and `description`;
  - `name`: lowercase letters, digits and hyphens, at most 64 characters, equal to the directory name;
  - `description`: at most 1024 characters, no angle brackets (`<` `>`);
  - keys limited to the spec's, plus the Claude Code extensions listed in CLAUDE_CODE_KEYS.
Local conventions:
  - `description` on one line (no YAML block scalar): it is the only trigger signal, keep it greppable;
  - body at most 500 lines (skill-creator's progressive-disclosure ceiling).

Usage: skill-lint.py [SKILL.md ...]   (no argument: every SKILL.md under the current directory)
Exit 1 on any error. Copied as-is into francoisgn/dotfiles (claude/skill-lint.py): keep both in step.
"""

import re
import sys
from pathlib import Path

import yaml

SPEC_KEYS = {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}
# Accepted by Claude Code, not part of the spec: fine locally, not portable to claude.ai / API uploads.
CLAUDE_CODE_KEYS = {"argument-hint", "disable-model-invocation", "user-invocable", "model"}
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
MAX_NAME, MAX_DESCRIPTION, MAX_COMPATIBILITY, MAX_BODY_LINES = 64, 1024, 500, 500


def lint(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.DOTALL)
    if not match:
        return ["no YAML frontmatter (--- ... ---) at the top"]
    raw, body = match.groups()
    try:
        meta = yaml.safe_load(raw)
    except yaml.YAMLError as exc:
        return [f"frontmatter is not valid YAML: {exc}"]
    if not isinstance(meta, dict):
        return ["frontmatter must be a mapping"]

    errors = []
    unknown = set(meta) - SPEC_KEYS - CLAUDE_CODE_KEYS
    if unknown:
        errors.append(f"unknown frontmatter keys: {', '.join(sorted(unknown))}")

    name = meta.get("name")
    if not isinstance(name, str) or not name:
        errors.append("missing `name`")
    else:
        if not NAME_RE.match(name):
            errors.append(f"`name` {name!r}: lowercase letters, digits and single hyphens only")
        if len(name) > MAX_NAME:
            errors.append(f"`name` is {len(name)} characters (max {MAX_NAME})")
        if name != path.parent.name:
            errors.append(f"`name` {name!r} differs from its directory {path.parent.name!r}")

    description = meta.get("description")
    if not isinstance(description, str) or not description.strip():
        errors.append("missing `description`")
    else:
        if len(description) > MAX_DESCRIPTION:
            errors.append(f"`description` is {len(description)} characters (max {MAX_DESCRIPTION})")
        if "<" in description or ">" in description:
            errors.append("`description` contains `<` or `>` (rejected by the spec); write NAME or [name] instead")
        if re.search(r"^description:\s*[>|]", raw, re.MULTILINE):
            errors.append("`description` must be one line (no YAML block scalar `>` or `|`)")

    compatibility = meta.get("compatibility")
    if isinstance(compatibility, str) and len(compatibility) > MAX_COMPATIBILITY:
        errors.append(f"`compatibility` is {len(compatibility)} characters (max {MAX_COMPATIBILITY})")

    body_lines = body.count("\n") + 1
    if body_lines > MAX_BODY_LINES:
        errors.append(f"body is {body_lines} lines (max {MAX_BODY_LINES}): move detail to references/")
    return errors


def main(argv: list[str]) -> int:
    paths = [Path(a) for a in argv] or sorted(Path(".").rglob("SKILL.md"))
    failed = 0
    for path in paths:
        if path.name != "SKILL.md":
            continue
        for error in lint(path):
            print(f"{path}: {error}")
            failed = 1
    return failed


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
