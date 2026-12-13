"""Integration tests. Run from the repository root with Gitleaks on PATH."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], text=True).strip()


class SyncTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src, self.dst = [Path(tmp.name) / name for name in ("source", "target")]
        for repo in (self.src, self.dst):
            repo.mkdir()
            git(repo, "init", "-q")
            git(repo, "config", "user.name", "Test")
            git(repo, "config", "user.email", "test@example.org")
            (repo / "demo.ts").write_text("before\n")
            git(repo, "add", ".")
            git(repo, "commit", "-qm", repo.name)
        (self.src / "demo.ts").write_text("after\n")
        (self.src / "excluded.ts").write_text("unrelated\n")
        git(self.src, "add", ".")
        git(self.src, "commit", "-qm", "Source change")

    def invoke(self, *args, ok=True):
        run = subprocess.run(
            [sys.executable, Path(__file__).with_name("sync.py"), self.src,
             self.dst, "HEAD~1", "HEAD", *args], capture_output=True, text=True,
        )
        self.assertEqual(run.returncode == 0, ok, run.stderr)
        return run.stdout

    def test_review_and_stage(self):
        before = git(self.dst, "rev-parse", "HEAD")
        review = self.invoke("demo.ts")
        self.assertNotIn("unrelated", review)
        self.assertEqual(git(self.dst, "status", "--porcelain"), "")
        self.invoke("demo.ts", "--approve", review.split()[-1])
        self.assertEqual(git(self.dst, "show", ":demo.ts"), "after")
        self.assertEqual(git(self.dst, "rev-parse", "HEAD"), before)
        self.assertFalse((self.dst / "excluded.ts").exists())

    def test_changed_target_invalidates_review(self):
        digest = self.invoke("demo.ts").split()[-1]
        git(self.dst, "commit", "--allow-empty", "-qm", "New target")
        self.invoke("demo.ts", "--approve", digest, ok=False)
        self.assertEqual(git(self.dst, "status", "--porcelain"), "")

    def test_reject_paths_and_dirty_target(self):
        for path in ("../demo.ts", ".env", "missing.ts", "config.json"):
            self.invoke(path, ok=False)
        (self.dst / "demo.ts").write_text("local work")
        self.invoke("demo.ts", ok=False)
        self.assertEqual((self.dst / "demo.ts").read_text(), "local work")


if __name__ == "__main__":
    unittest.main()
