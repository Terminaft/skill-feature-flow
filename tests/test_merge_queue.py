"""Integration tests using temporary Git repositories and real competing processes."""

from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest


QUEUE = Path(__file__).resolve().parents[1] / "skills/feature-flow/scripts/merge_queue.py"
CLI = [sys.executable, str(QUEUE)]
FAIL = [sys.executable, "-c", "raise SystemExit(17)"]


class QueueTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.primary = self.root / "main checkout"
        self.primary.mkdir()
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.org")
        self.git("config", "commit.gpgSign", "false")
        self.git("config", "core.hooksPath", str(self.root / "no-hooks"))
        self.base = self.commit(self.primary, "original")
        self.state = self.primary / ".git/feature-flow/queue"
        self.pending = self.state / "pending.json"

    def git(self, *args, cwd=None):
        return subprocess.check_output(["git", *args], cwd=cwd or self.primary, text=True).strip()

    def commit(self, path, text, file=None):
        (path / (file or text)).write_text(text)
        self.git("add", ".", cwd=path)
        self.git("commit", "-qm", "feat: added " + text, cwd=path)
        return self.git("rev-parse", "HEAD", cwd=path)

    def feature(self, name, file=None):
        child = self.root / name
        branch = "feature/" + name
        self.git("worktree", "add", "-q", "-b", branch, str(child), self.base)
        sha = self.commit(child, name, file)
        return ["merge", branch, "--tested", sha, "-m", "feat: added " + name, "--"]

    def invoke(self, args, success=True, cwd=None):
        result = subprocess.run(CLI + args, cwd=cwd or self.primary, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=15)
        self.assertEqual(result.returncode == 0, success, result.stdout)
        return result.stdout

    def start(self, args, name):
        log = (self.root / (name + ".log")).open("w")
        self.addCleanup(log.close)
        proc = subprocess.Popen(CLI + args, cwd=self.root / name,
                                stdout=log, stderr=subprocess.STDOUT)

        def reap():
            if proc.poll() is None:
                proc.kill()
                proc.wait()

        self.addCleanup(reap)
        return proc

    def wait_for(self, condition):
        until = time.monotonic() + 10
        while not condition():
            if time.monotonic() > until:
                self.fail("Timed out. " + self.logs())
            time.sleep(0.02)

    def logs(self):
        return "\n".join(p.read_text() for p in self.root.glob("*.log"))

    def test_merge_commit_with_the_tested_tree_skips_checks(self):
        args = self.feature("one")
        out = self.invoke(args + FAIL, cwd=self.root / "one")
        self.assertIn("Skipping", out)
        self.assertNotEqual(self.git("rev-parse", "HEAD"), args[3])
        self.assertEqual(self.git("rev-parse", "HEAD^{tree}"),
                         self.git("rev-parse", args[3] + "^{tree}"))
        self.assertIn("already in main", self.invoke(args + FAIL))
        self.assertFalse(self.pending.exists())

    def test_fifo_across_worktrees_and_cancelled_waiter(self):
        # The first merge must run checks. Pause inside them while other jobs queue.
        one, two, three = [self.feature(n) for n in ("one", "two", "three")]
        self.commit(self.primary, "other")
        job = """
import os, sys, time
from pathlib import Path
assert os.environ["FEATURE_FLOW_BASE"] == sys.argv[1]
assert (Path.cwd() / "other").exists()
with Path("../order").open("a") as out:
    out.write(sys.argv[2] + " start\\n")
limit = time.monotonic() + 12
while not Path("../go").exists():
    assert time.monotonic() < limit
    time.sleep(.02)
with Path("../order").open("a") as out:
    out.write(sys.argv[2] + " done\\n")
"""
        check = [sys.executable, "-c", job, self.base]
        order = self.root / "order"
        first = self.start(one + check + ["one"], "one")
        self.wait_for(lambda: order.exists() and "one start" in order.read_text())
        cancelled = self.start(["run", "--expect", self.base, "--"] + FAIL, "main checkout")
        self.wait_for(lambda: "Queued #2" in self.logs())
        second = self.start(two + check + ["two"], "two")
        self.wait_for(lambda: "Queued #3" in self.logs())
        cancelled.kill()
        cancelled.wait(timeout=5)
        third = self.start(three + check + ["three"], "three")
        self.wait_for(lambda: "Queued #4" in self.logs())
        self.assertEqual(self.git("rev-parse", "HEAD^2"), one[3])
        (self.root / "go").touch()
        for proc in (first, second, third):
            self.assertEqual(proc.wait(timeout=15), 0, self.logs())
        self.assertEqual(order.read_text().splitlines(), [
            "one start", "one done", "two start", "two done", "three start", "three done"])
        self.assertEqual(self.git("rev-parse", "HEAD^2"), three[3])
        self.assertEqual(list(self.state.glob("*.ticket")), [])

    def test_failure_blocks_merge_and_publication_until_resume(self):
        one, two = self.feature("one"), self.feature("two")
        self.commit(self.primary, "other")
        self.assertIn("paused", self.invoke(one + FAIL, False))
        head = self.git("rev-parse", "HEAD")
        self.assertTrue(self.pending.exists())
        self.assertIn("pending", self.invoke(two + FAIL, False))
        publish = ["run", "--expect", head, "--", "git", "rev-parse", "HEAD"]
        self.assertIn("pending", self.invoke(publish, False))
        self.assertIn("different tested SHA", self.invoke(
            ["resume", "--tested", two[3], "--", "git", "status"], False))
        self.assertIn("Supply", self.invoke(["resume", "--tested", one[3]], False))
        self.assertEqual(self.git("rev-parse", "HEAD"), head)
        self.invoke(["resume", "--tested", one[3], "--", "git", "diff", "--check", self.base])
        self.assertFalse(self.pending.exists())
        self.invoke(publish)
        self.invoke(two + ["git", "diff", "--check", self.base])
        self.assertIn("moved", self.invoke(publish, False))

    def test_interrupted_verifier_retains_the_gate_and_releases_the_lock(self):
        one = self.feature("one")
        self.commit(self.primary, "different")
        job = """
from pathlib import Path
import time
Path("../started").touch()
limit = time.monotonic() + 10
while not Path("../done").exists() and time.monotonic() < limit:
    time.sleep(.02)
"""
        verifier = self.start(one + [sys.executable, "-c", job], "one")
        self.wait_for(lambda: (self.root / "started").exists())
        verifier.kill()
        verifier.wait(timeout=5)
        (self.root / "done").touch()
        self.assertTrue(self.pending.exists())
        self.invoke(["resume", "--tested", one[3], "--", "git", "diff", "--check", self.base])
        self.assertFalse(self.pending.exists())
        self.assertEqual(list(self.state.glob("*.ticket")), [])

    def test_conflict_requires_an_explicit_resolution(self):
        one = self.feature("one", "original")
        self.commit(self.primary, "different", "original")
        self.invoke(one + FAIL, False)
        self.assertTrue(self.pending.exists())
        self.assertIn("MERGE_HEAD", self.invoke(["resume", "--tested", one[3]], False))
        self.commit(self.primary, "combined", "original")
        self.assertIn("Testing integrated", self.invoke(["resume", "--tested", one[3], "--"] + FAIL, False))
        self.invoke(["resume", "--tested", one[3], "--", "git", "diff", "--check", self.base])

    def test_aborted_merge_does_not_leave_a_permanent_gate(self):
        one = self.feature("one", "original")
        before = self.commit(self.primary, "different", "original")
        self.invoke(one + FAIL, False)
        self.git("merge", "--abort")
        self.assertIn("No merge landed", self.invoke(["resume", "--tested", one[3]], False))
        self.assertFalse(self.pending.exists())
        self.assertEqual(self.git("rev-parse", "HEAD"), before)

    def test_stale_tip_and_dirty_primary_do_not_start_a_merge(self):
        one = self.feature("one")
        self.commit(self.root / "one", "unverified")
        self.assertIn("tested SHA", self.invoke(one + FAIL, False))
        two = self.feature("two")
        (self.primary / "untracked").touch()
        self.assertIn("dirty", self.invoke(two + FAIL, False))
        self.assertEqual(self.git("rev-parse", "HEAD"), self.base)
        self.assertFalse(self.pending.exists())

    def test_unchanged_previously_verified_main_tree(self):
        one, two = self.feature("one"), self.feature("two", "one")
        # Give two the same change to 'one', with extra files only on main.
        two[3] = self.commit(self.root / "two", "one", "one")
        self.commit(self.primary, "extra")
        self.invoke(one + ["git", "diff", "--check", self.base])
        before = self.git("rev-parse", "HEAD^{tree}")
        self.assertIn("Skipping", self.invoke(two + FAIL))
        self.assertEqual(self.git("rev-parse", "HEAD^{tree}"), before)


if __name__ == "__main__":
    unittest.main()
