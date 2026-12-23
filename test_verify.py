import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from verify import demo, snapshot


class RestoreTests(unittest.TestCase):
    def test_demo_distinguishes_all_outcomes(self):
        self.assertEqual(demo(), {"matched": 1, "missing": ["receipt.txt"],
                                 "unexpected": ["extra.txt"], "changed": ["notes.txt"]})

    def test_nested_binary_and_empty_file(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "nested").mkdir()
            (root / "nested" / "résumé.bin").write_bytes(bytes(range(256)))
            (root / "empty").touch()
            self.assertEqual(set(snapshot(root)), {"nested/résumé.bin", "empty"})

    def test_cli_match_change_and_refusal_to_overwrite_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            data = root / "data"
            data.mkdir()
            item = data / "file.txt"
            item.write_bytes(b"original")
            manifest = root / "manifest.json"

            def run(operation):
                return subprocess.run([sys.executable, str(Path(__file__).with_name("verify.py")),
                                       operation, str(data), str(manifest)], capture_output=True)

            self.assertEqual(run("baseline").returncode, 0)
            self.assertEqual(run("baseline").returncode, 2)
            self.assertEqual(run("verify").returncode, 0)
            item.write_bytes(b"changed")
            result = run("verify")
            self.assertEqual(result.returncode, 1)
            self.assertEqual(json.loads(result.stdout)["changed"], ["file.txt"])

    def test_symbolic_links_are_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            data = root / "data"
            data.mkdir()
            external = root / "external.txt"
            external.write_bytes(b"outside")
            try:
                (data / "linked.txt").symlink_to(external)
            except OSError as error:
                self.skipTest(f"symlink creation is unavailable: {error}")
            with self.assertRaisesRegex(ValueError, "linked path"):
                snapshot(data)


if __name__ == "__main__":
    unittest.main()
