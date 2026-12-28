"""原创合成表格测试，不调用 EDA。"""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from openpyxl import Workbook

SCRIPTS = Path(__file__).resolve().parents[1] / '.agents/skills/aieda-design/scripts'
sys.path.insert(0, str(SCRIPTS))
from check_bom import check
from revise import validate_config


class BomTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)

    def sheet(self, name, rows):
        book = Workbook()
        for row in rows:
            book.active.append(row)
        path = self.root / name
        book.save(path)
        return path

    def bom(self, rows):
        return self.sheet('bom.xlsx', [['Designator','Supplier Part','Manufacturer Part','Footprint'], *rows])

    def placement(self, rows):
        return self.sheet('placement.xlsx', [['Designator','Device','Footprint'], *rows])

    def test_same_revision_and_exact_supplier_suffix(self):
        b = self.bom([['R1,R2','C100002','TEST-B','R0603']])
        p = self.placement([['R1','TEST-B_C100002','R0603'],['R2','TEST-B','R0603']])
        self.assertEqual(check(b,p,'R1','C100002'), [])

    def test_stale_bom_is_rejected(self):
        b = self.bom([['R1','C100001','TEST-A','R0603']])
        p = self.placement([['R1','TEST-B','R0603']])
        errors = check(b,p,'R1','C100002')
        self.assertIn('device/footprint mismatch R1',errors)
        self.assertIn('expected supplier part mismatch R1',errors)

    def test_duplicate_missing_and_wrong_suffix(self):
        b = self.bom([['R1,R1,R2','C100002','TEST-B','R0603']])
        p = self.placement([['R1','TEST-B_C999999','R0603']])
        errors = check(b,p,'R1','C100002')
        self.assertIn('BOM duplicate R1',errors)
        self.assertIn('missing R2',errors)
        self.assertIn('device/footprint mismatch R1',errors)

    def test_wrong_footprint_is_rejected(self):
        b = self.bom([['R1','C100002','TEST-B','R0603']])
        p = self.placement([['R1','TEST-B_C100002','R0805']])
        self.assertEqual(check(b,p,'R1','C100002'), ['device/footprint mismatch R1'])

    def test_unknown_fields_fail(self):
        b = self.bom([['R1','C100002',None,'R0603']])
        p = self.placement([['R1','TEST-B','R0603']])
        self.assertIn('unknown R1',check(b,p,'R1','C100002'))


class ConfigTests(unittest.TestCase):
    def config(self):
        return {'schematic_name':'Example','page_name':'P1','page_uuid':'page', 'pcb_uuid':'board',
                'ref':'R1','old_part':'C100001','new_part':'C100002',
                'approved':{'Value':'10kΩ','Tolerance':'±1%','Power(Watts)':'100mW',
                            'Voltage-Supply(Max)':'75V','Supplier Footprint':'0603'}}

    def test_valid(self):
        validate_config(self.config())

    def test_same_part_and_non_resistor_rejected(self):
        for key,value in [('new_part','C100001'),('ref','U1'),('old_part','')]:
            c=self.config();c[key]=value
            with self.assertRaises(ValueError): validate_config(c)

    def test_missing_spec_and_template_rejected(self):
        c=self.config();del c['approved']['Voltage-Supply(Max)']
        with self.assertRaises(ValueError): validate_config(c)
        template=SCRIPTS.parent/'references/config.template.json'
        with self.assertRaises(ValueError): validate_config(json.loads(template.read_text(encoding='utf8')))


if __name__ == '__main__':
    unittest.main()
