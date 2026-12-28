import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'examples/native_divider/summarize.py'


class NativeSummaryTests(unittest.TestCase):
    def test_summary_requires_complete_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            p = subprocess.run([sys.executable, '-B', str(SCRIPT), '--run', str(root),
                                '--out', str(root / 'summary.json')], capture_output=True)
            self.assertNotEqual(p.returncode, 0)
            self.assertFalse((root / 'summary.json').exists())

    def test_summary_omits_local_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            def write(path, data):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(data), encoding='utf8')
            def receipt(path, data):
                write(root / path, {'ok': True, 'value': data, 'logs': [temp]})
            receipt('receipts/doctor.stdout', {'versionMatch': True, 'bridgeVersion': '4.1.128.test'})
            receipt('receipts/verify-invoke.stdout', {'netlistVerified': True, 'drc': 0, 'rats': 0})
            receipt('revision/receipts/revise.stdout', {'ref': 'R1', 'old': 'C23186', 'newPart': 'C144111',
                                                        'geometryUnchanged': True, 'networksUnchanged': True})
            receipt('revision/receipts/verify-export.stdout', {'reopened': True, 'drc': 0, 'rats': 0})
            write(root / 'revision/receipts/bom-check.json', {'pass': True})
            exports = root / 'revision/project/manufacturing/aieda-revision'
            exports.mkdir(parents=True)
            for name in ('revision-Gerber.zip', 'revision-BOM.xlsx', 'revision-PickPlace.xlsx'):
                (exports / name).write_bytes(b'x')
            subprocess.run([sys.executable, '-B', str(SCRIPT), '--run', str(root),
                            '--out', str(root / 'summary.json')], check=True)
            report = (root / 'summary.json').read_text(encoding='utf8')
            self.assertNotIn(temp, report)
            self.assertTrue(json.loads(report)['bom_placement_check'])


if __name__ == '__main__':
    unittest.main()
