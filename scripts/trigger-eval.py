#!/usr/bin/env python3
"""Which skill does `claude -p` pick for each query, with all competing skills installed?

Usage: trigger-eval.py CASES.json RUNS OUT.json SKILLS_DIR [SKILLS_DIR ...]
Every SKILLS_DIR/*/SKILL.md is copied into a throwaway project (.claude/skills/), so neighbours compete as they do
for real; only project settings are loaded (no user plugins). Calls `claude -p` (tokens): run by hand, never in CI.
Example: scripts/trigger-eval.py evals/trigger-cases.json 2 /tmp/out.json plugins/app-publish/skills ~/Git/dotfiles/claude/skills
A run stops at the first tool call: Skill -> its name, any other tool -> "none" (answered without a skill).
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def run(sandbox, query):
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    cmd = ["claude", "-p", query, "--output-format", "stream-json", "--verbose", "--setting-sources", "project"]
    proc = subprocess.Popen(cmd, cwd=sandbox, env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    picked = "none"
    try:
        for line in proc.stdout:
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if event.get("type") != "assistant":
                continue
            uses = [c for c in event["message"].get("content", []) if c.get("type") == "tool_use"]
            if uses:
                use = uses[0]
                picked = use["input"].get("skill", "?") if use["name"] == "Skill" else "none"
                break
    finally:
        proc.kill()
        proc.wait()
    return picked.split(":")[-1]


def main(cases_path, runs, out, *skill_dirs):
    sandbox = tempfile.mkdtemp(prefix="trigger-eval-")
    for skills in skill_dirs:
        for skill in Path(skills).expanduser().glob("*/SKILL.md"):
            shutil.copytree(skill.parent, Path(sandbox, ".claude/skills", skill.parent.name))
    cases = json.loads(Path(cases_path).read_text())
    jobs = [(i, r) for i in range(len(cases)) for r in range(int(runs))]
    with ThreadPoolExecutor(6) as pool:
        picks = list(pool.map(lambda job: run(sandbox, cases[job[0]]["q"]), jobs))
    for (i, _), pick in zip(jobs, picks):
        cases[i].setdefault("picks", []).append(pick)
    Path(out).write_text(json.dumps(cases, ensure_ascii=False, indent=1))
    for c in cases:
        good = sum(p in c["ok"] for p in c["picks"])
        tol = sum(p in c.get("also", []) for p in c["picks"])
        mark = "PASS" if good == len(c["picks"]) else ("TOL " if good + tol == len(c["picks"]) else "FAIL")
        print(f"{mark} {'/'.join(c['ok']):18} <- {','.join(c['picks']):40} {c['q'][:70]}")

    shutil.rmtree(sandbox)


if __name__ == "__main__":
    main(*sys.argv[1:])
