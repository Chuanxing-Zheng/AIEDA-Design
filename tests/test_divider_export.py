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

    def test_header_requires_plated_drill(self):
        self.sheet('divider-BOM.xlsx', [['Designator','Supplier Part','Manufacturer Part','Footprint'],
            ['R1','C1','M1','R0603'], ['R2','C2','M2','R0603'], ['J1','C3','M3','HDR']])
        self.sheet('divider-PickPlace.xlsx', [['Designator','Device','Footprint'],
            ['R1','M1_C1','R0603'], ['R2','M2_C2','R0603'], ['J1','M3_C3','HDR']])
        self.assertIn('missing or incomplete plated drill', module.validate(self.root,'C1','C2','C3')['errors'])
        with zipfile.ZipFile(self.root/'divider-Gerber.zip','a') as z:
            z.writestr('Drill_PTH_Through.DRL', 'X1Y2\nX3Y2\nX5Y2\n')
        result = module.validate(self.root,'C1','C2','C3')
        self.assertTrue(result['pass'], result)
        self.assertEqual(result['plated_drill_holes'], 3)

    def test_header_drill_diameter(self):
        self.sheet('divider-BOM.xlsx', [['Designator','Supplier Part','Manufacturer Part','Footprint'],
            ['R1','C1','M1','R0603'], ['R2','C2','M2','R0603'], ['J1','C3','M3','HDR']])
        self.sheet('divider-PickPlace.xlsx', [['Designator','Device','Footprint'],
            ['R1','M1_C1','R0603'], ['R2','M2_C2','R0603'], ['J1','M3_C3','HDR']])
        with zipfile.ZipFile(self.root/'divider-Gerber.zip','a') as z:
            z.writestr('Drill_PTH_Through.DRL',
                       'M48\nMETRIC,LZ\nT01C1.02000\n%\nT01\nX1Y2\nX3Y2\nX5Y2\nM30')
        self.assertTrue(module.validate(self.root,'C1','C2','C3',1.02)['pass'])
        self.assertIn('plated drill diameter mismatch',
                      module.validate(self.root,'C1','C2','C3',1.0)['errors'])
