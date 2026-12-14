"""The suite must not change the repo's own files (a flaky example once lost `applies-to`).

`discover` imports every module before running any test and runs modules in name order, so the
snapshot below is taken before the suite starts and this module (named `zz`) checks after it.
"""
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def tree():
    """git status plus a hash of every changed or untracked file, ignoring bytecode caches."""
    try:
        out = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "-uall"], capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    lines = [l for l in out.splitlines() if "__pycache__" not in l]
    return {l: (ROOT / l[3:]).read_bytes() if (ROOT / l[3:]).is_file() else None for l in lines}


BEFORE = tree()


class TreeStaysClean(unittest.TestCase):
    def test_the_suite_changed_no_file_in_the_repo(self):
        if BEFORE is None:
            self.skipTest("not a git checkout")
        self.assertEqual(tree(), BEFORE)


if __name__ == "__main__":
    unittest.main()
