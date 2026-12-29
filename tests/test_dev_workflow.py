"""Tests of plugins/dev-workflow (no network): the skills are self-contained, and the local-check skeleton gives its
three results. The skeleton's cases come from Belayline's scripts/tests/test_local_check.py."""

import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SKILLS = ROOT / "plugins/dev-workflow/skills"
SKELETON = SKILLS / "local-check/assets/local-check.sh"
BEGIN, END = "# >>> steps", "# <<< steps"
OK, FAILED, INCOMPLETE, USAGE = 0, 1, 2, 64


def with_steps(*steps):
    text = SKELETON.read_text(encoding="utf-8")
    start, end = text.index(BEGIN), text.index(END)
    return text[:start] + BEGIN + "\n" + "\n".join(steps) + "\n" + text[end:]


def step(name, cmd, tools="", paths=""):
    return f'step "{name}" "{tools}" "{paths}" <<\'CMD\'\n{cmd}\nCMD'


class SelfContained(unittest.TestCase):
    """Belayline copies each skill folder alone, unmodified."""

    def test_the_three_skills_keep_their_names(self):
        self.assertEqual({p.name for p in SKILLS.iterdir()}, {"intent", "feedback-triage", "local-check"})

    def test_no_path_outside_the_skill_folder(self):
        for path in SKILLS.rglob("*"):
            if path.is_file():
                text = path.read_text(encoding="utf-8")
                self.assertNotIn("CLAUDE_PLUGIN_ROOT", text, path)
                self.assertNotIn("CLAUDE_SKILL_DIR", text, path)
                self.assertNotIn("../", text, path)

    def test_relative_links_stay_in_the_folder(self):
        for skill in SKILLS.glob("*/SKILL.md"):
            for target in re.findall(r"\]\((?!https?://|#)([^)]+)\)", skill.read_text(encoding="utf-8")):
                resolved = (skill.parent / target).resolve()
                self.assertTrue(resolved.is_file(), f"{skill}: {target}")
                self.assertTrue(resolved.is_relative_to(skill.parent), f"{skill}: {target}")


class LocalCheckResults(unittest.TestCase):
    def setUp(self):
        self.repo = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.repo)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") and k != "LOCAL_CHECK_BASE"}
        self.git("init", "-q", "-b", "main")
        (self.repo / "scripts").mkdir()
        (self.repo / "README.md").write_text("x\n")
        self.git("add", "-A")
        self.git("-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "init", "--no-verify")

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.repo), *args], check=True, env=self.env)

    def check(self, text, *args, **env):
        path = self.repo / "scripts/local-check.sh"
        path.write_text(text, encoding="utf-8")
        return subprocess.run(
            ["bash", str(path), *args],
            check=False,
            cwd=self.repo,
            capture_output=True,
            text=True,
            env={**self.env, **env},
        )

    def assert_result(self, proc, code, word):
        self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
        self.assertRegex(proc.stdout, rf"(?m)^Result: {word}\b")

    def test_executable(self):
        self.assertTrue(os.access(SKELETON, os.X_OK))

    def test_ok(self):
        self.assert_result(self.check(with_steps(step("a", "true"), step("b", "echo hi"))), OK, "OK")

    def test_failed_names_the_step_and_runs_the_next(self):
        proc = self.check(with_steps(step("bad", "exit 3"), step("after", "true")))
        self.assert_result(proc, FAILED, "FAILED")
        self.assertRegex(proc.stdout, r"(?m)^ +FAILED +bad \(exit 3\)$")
        self.assertRegex(proc.stdout, r"(?m)^ +ok +after$")

    def test_missing_tool_is_incomplete_and_named(self):
        proc = self.check(with_steps(step("good", "true"), step("lint", "true", tools="no-such-tool-xyz")))
        self.assert_result(proc, INCOMPLETE, "INCOMPLETE")
        self.assertIn("missing: no-such-tool-xyz", proc.stdout)

    def test_too_old_tool_is_incomplete(self):
        proc = self.check(with_steps(step("lint", "true", tools="bash>=999.0")))
        self.assert_result(proc, INCOMPLETE, "INCOMPLETE")

    def test_other_host_is_incomplete(self):
        proc = self.check(with_steps(step("mac build", "true", tools="os:NoSuchOS")))
        self.assert_result(proc, INCOMPLETE, "INCOMPLETE")

    def test_failure_wins_over_incomplete(self):
        proc = self.check(with_steps(step("bad", "false"), step("lint", "true", tools="no-such-tool-xyz")))
        self.assert_result(proc, FAILED, "FAILED")

    def test_untouched_skeleton_is_incomplete(self):
        self.assert_result(self.check(SKELETON.read_text(encoding="utf-8")), INCOMPLETE, "INCOMPLETE")

    def quick(self, *steps, base="HEAD"):
        env = {"LOCAL_CHECK_BASE": base} if base else {}
        return self.check(with_steps(*steps), "--quick", **env).stdout

    def commit(self, *paths):
        self.git("add", "-A", *paths)
        self.git("-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "c", "--no-verify")

    def test_quick_runs_only_steps_whose_paths_changed(self):
        (self.repo / "src").mkdir()
        (self.repo / "src/new.txt").write_text("untracked\n")
        steps = (step("src", "true", paths="src/*"), step("docs", "false", paths="docs/*"), step("always", "true"))
        out = self.quick(*steps)
        self.assertRegex(out, r"(?m)^ +ok +src$")
        self.assertRegex(out, r"(?m)^ +skipped +docs \(quick: .*\)$")
        self.assertRegex(out, r"(?m)^ +ok +always$")
        self.assertRegex(out, r"(?m)^Result: OK$")
        self.assert_result(self.check(with_steps(*steps), "--full"), FAILED, "FAILED")

    def test_quick_sees_committed_changes_and_the_old_path_of_a_rename(self):
        self.git("tag", "base")
        self.git("mv", "README.md", "README.txt")
        self.commit()
        out = self.quick(step("old", "true", paths="README.md"), step("new", "true", paths="README.txt"), base="base")
        self.assertRegex(out, r"(?m)^ +ok +old$")
        self.assertRegex(out, r"(?m)^ +ok +new$")

    def test_quick_finds_the_base_on_origin(self):
        for ref in ("origin/main", "origin/master"):
            with self.subTest(ref):
                self.git("update-ref", f"refs/remotes/{ref}", "HEAD")
                out = self.quick(step("docs", "true", paths="docs/*"), base=None)
                self.assertIn(f"changes since {ref}", out)
                self.assertRegex(out, r"(?m)^ +skipped +docs ")
                self.git("update-ref", "-d", f"refs/remotes/{ref}")

    def test_quick_without_a_base_runs_every_step(self):
        self.git("branch", "-m", "work")
        out = self.quick(step("docs", "true", paths="docs/*"), base=None)
        self.assertRegex(out, r"(?m)^ +ok +docs$")
        self.assertIn("no base branch found", out)

    def test_a_step_stops_at_its_first_failing_command(self):
        self.assert_result(self.check(with_steps(step("two", "false\ntrue"))), FAILED, "FAILED")

    def test_recent_enough_tool_is_accepted(self):
        self.assert_result(self.check(with_steps(step("lint", "true", tools="bash>=1.0"))), OK, "OK")

    def test_docker_without_its_daemon_is_incomplete(self):
        fake = self.repo / "bin/docker"
        fake.parent.mkdir()
        fake.write_text("#!/bin/sh\nexit 1\n")
        fake.chmod(0o755)
        path = f"{fake.parent}{os.pathsep}{os.environ['PATH']}"
        proc = self.check(with_steps(step("image", "true", tools="docker")), PATH=path)
        self.assert_result(proc, INCOMPLETE, "INCOMPLETE")
        self.assertIn("docker daemon", proc.stdout)

    def test_unknown_option_is_a_usage_error(self):
        self.assertEqual(self.check(with_steps(step("a", "true")), "--bogus").returncode, USAGE)


if __name__ == "__main__":
    unittest.main()
