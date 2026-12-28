import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

DEMO = Path(__file__).resolve().parents[1] / 'examples/offline_demo.py'


class DemoTests(unittest.TestCase):
    def test_demo_and_existing_output_protection(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / 'demo'
            cmd = [sys.executable, '-B', str(DEMO), '--out', str(out)]
            first = subprocess.run(cmd, capture_output=True, encoding='utf8', errors='replace', timeout=90)
            self.assertEqual(first.returncode, 0, first.stderr + first.stdout)
            report = json.loads((out / 'report.json').read_text(encoding='utf8'))
            self.assertTrue(report['passed'])
            self.assertEqual(len(report['cases']), 3)
            before = (out / 'report.json').read_bytes()
            second = subprocess.run(cmd, capture_output=True, encoding='utf8', errors='replace', timeout=90)
            self.assertNotEqual(second.returncode, 0)
            self.assertEqual(before, (out / 'report.json').read_bytes())


if __name__ == '__main__':
    unittest.main()
