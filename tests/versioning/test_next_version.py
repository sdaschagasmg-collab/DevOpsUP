import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "next_version.py"


class VersioningTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.repo = self.directory.name
        self.git("init", "--quiet")
        self.git("config", "user.name", "Version Test")
        self.git("config", "user.email", "version-test@example.invalid")
        self.commit("chore: initial")
        self.git("tag", "v1.0.3")

    def git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.repo, check=True, capture_output=True, text=True
        ).stdout.strip()

    def commit(self, message):
        self.git("commit", "--quiet", "--allow-empty", "-m", message)

    def run_version(self):
        return subprocess.run(
            [sys.executable, os.fspath(SCRIPT)],
            cwd=self.repo,
            capture_output=True,
            text=True,
        )

    def assert_version(self, version, create_tag):
        result = self.run_version()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.splitlines(),
            [f"version={version}", f"create_tag={str(create_tag).lower()}"],
        )

    def test_patch_and_scope(self):
        self.commit("fix(api): correct a response")
        self.assert_version("v1.0.4", True)

    def test_highest_impact_wins_and_resets_patch(self):
        self.commit("fix: correction")
        self.commit("feat(api): new capability")
        self.assert_version("v1.1.0", True)

    def test_breaking_header(self):
        self.commit("feat(api)!: incompatible change")
        self.assert_version("v2.0.0", True)

    def test_breaking_footer_on_non_release_type(self):
        self.commit("refactor: change\n\nBREAKING CHANGE: incompatible contract")
        self.assert_version("v2.0.0", True)

    def test_breaking_hyphenated_footer(self):
        self.commit("chore: change\n\nBREAKING-CHANGE: incompatible contract")
        self.assert_version("v2.0.0", True)

    def test_docs_only_does_not_release(self):
        self.commit("docs: update guide")
        self.commit("Merge pull request #1 from feature")
        self.assert_version("", False)

    def test_tag_on_head_supports_retry(self):
        self.assert_version("v1.0.3", False)

    def test_ignores_prerelease_and_unreachable_tags(self):
        self.git("tag", "v99.0.0-rc.1")
        self.git("checkout", "--quiet", "-b", "other")
        self.commit("feat: unrelated")
        self.git("tag", "v9.0.0")
        self.git("checkout", "--quiet", "-")
        self.commit("fix: correction")
        self.assert_version("v1.0.4", True)

    def test_fails_without_stable_baseline(self):
        self.git("tag", "-d", "v1.0.3")
        result = self.run_version()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("No reachable stable SemVer tag", result.stderr)


if __name__ == "__main__":
    unittest.main()
