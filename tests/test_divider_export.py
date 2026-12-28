import importlib.util
from pathlib import Path
import tempfile
import unittest
import zipfile

from openpyxl import Workbook

SCRIPT = Path(__file__).resolve().parents[1]/'.agents/skills/aieda-design/scripts/divider/check_export.py'
spec = importlib.util.spec_from_file_location('divider_check_export', SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class DividerExportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.sheet('divider-BOM.xlsx', [['Designator','Supplier Part','Manufacturer Part','Footprint'],
                                        ['R1','C1','M1','R0603'], ['R2','C2','M2','R0603']])
        self.sheet('divider-PickPlace.xlsx', [['Designator','Device','Footprint'],
                                              ['R1','M1_C1','R0603'], ['R2','M2_C2','R0603']])
        self.gerber(['top.GTL','bottom.GBL','outline.GKO'])

    def sheet(self, name, rows):
        book = Workbook()
        for row in rows:
            book.active.append(row)
        book.save(self.root/name)
        book.close()

    def gerber(self, names):
        with zipfile.ZipFile(self.root/'divider-Gerber.zip','w') as z:
            for name in names:
                z.writestr(name, 'synthetic')

    def test_valid(self):
        self.assertTrue(module.validate(self.root,'C1','C2')['pass'])

    def test_wrong_part(self):
        self.assertFalse(module.validate(self.root,'C1','C3')['pass'])

    def test_missing_outline(self):
        self.gerber(['top.GTL','bottom.GBL'])
        self.assertIn('missing Gerber .GKO',module.validate(self.root,'C1','C2')['errors'])
