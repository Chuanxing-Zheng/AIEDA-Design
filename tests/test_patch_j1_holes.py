import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

from test_layout_geometry import fixture

SCRIPTS = Path(__file__).resolve().parents[1]/'.agents/skills/aieda-design/scripts/divider'
sys.path.insert(0, str(SCRIPTS))
import check_layout_geometry as geometry
import patch_j1_holes as patch


class HolePatchTests(unittest.TestCase):
    def test_changes_only_target_holes(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'board.epcb2'
            original = fixture()
            p.write_text(original, encoding='utf8')
            changed = patch.patch_text(original, geometry.documents(p), 1.02)
            p.write_text(changed, encoding='utf8')
            result = geometry.check(p)['components']['J1']['mechanical_review']
            self.assertTrue(result['holes_match_recommendation'])
            with self.assertRaises(ValueError):
                patch.patch_text(changed, geometry.documents(p), 1.02)

    def test_rejects_wrong_part(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'board.epcb2'
            original = fixture().replace('C56435377', 'C123')
            p.write_text(original, encoding='utf8')
            with self.assertRaises(ValueError):
                patch.patch_text(original, geometry.documents(p), 1.02)
