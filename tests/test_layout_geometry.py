import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1]/'.agents/skills/aieda-design/scripts/divider/check_layout_geometry.py'
spec = importlib.util.spec_from_file_location('geometry', SCRIPT)
geometry = importlib.util.module_from_spec(spec)
spec.loader.exec_module(geometry)


def rect(x0,y0,x1,y1):
    return [x0,y0,'L',x1,y0,x1,y1,x0,y1,x0,y0]


def fixture(angle=0, r2x=700, pitch=100, body=True, plated=True, hole=39.37):
    lines = []
    def add(kind, value, uid=None):
        h = {'type':kind}
        if uid is not None:
            h['id'] = uid
        lines.append(json.dumps(h)+'||'+json.dumps(value)+'|')
    add('DOCHEAD',{'docType':'FOOTPRINT','uuid':'r'})
    add('POLY',{'layerId':48,'path':rect(-30,-15,30,15)},'s')
    add('DOCHEAD',{'docType':'FOOTPRINT','uuid':'j'})
    if body:
        add('POLY',{'layerId':48,'path':rect(-150,-50,150,50)},'s')
    for n,x in enumerate((-pitch,0,pitch),1):
        add('PAD',{'num':str(n),'centerX':x,'centerY':0,
                   'plated':plated,'padOffsetX':0,'padOffsetY':0,'specialPad':[],
                   'hole':{'holeType':'ROUND','width':hole,'height':hole},
                   'defaultPad':{'padType':'RECT' if n==1 else 'ELLIPSE',
                                 'width':70.866,'height':70.866}},str(n))
    add('DOCHEAD',{'docType':'DEVICE','uuid':'device-j'})
    add('META',{'attributes':{'Supplier Part':'C56435377'}},'META')
    add('DOCHEAD',{'docType':'PCB','uuid':'b'})
    add('POLY',{'layerId':11,'path':rect(0,0,1000,800)},'outline')
    for ref,fp,x,y in [('J1','j',500,600),('R1','r',300,200),('R2','r',r2x,200)]:
        add('COMPONENT',{'layerId':1,'angle':angle,'x':x,'y':y},ref)
        for key,val in [('Designator',ref),('Footprint',fp)]:
            add('ATTR',{'parentId':ref,'key':key,'value':val},ref+key)
        if ref == 'J1':
            add('ATTR',{'parentId':ref,'key':'Device','value':'device-j'},'J1Device')
    return '\n'.join(lines)


class GeometryTests(unittest.TestCase):
    def run_fixture(self, **kwargs):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'board.epcb2'
            p.write_text(fixture(**kwargs),encoding='utf8')
            return geometry.check(p)

    def test_valid(self):
        r=self.run_fixture()
        self.assertTrue(r['pass'],r)
        self.assertEqual(r['components']['J1']['pitch_mm'],[2.54,2.54])
        self.assertFalse(r['mechanical_courtyard_verified'])
        review = r['components']['J1']['mechanical_review']
        self.assertFalse(review['holes_match_recommendation'])
        self.assertTrue(review['review_required'])
        self.assertEqual(review['pads'][0]['min_annulus_mm'], 0.4)

    def test_non_plated_and_invalid_annulus(self):
        with self.assertRaises(ValueError):
            self.run_fixture(plated=False)
        with self.assertRaises(ValueError):
            self.run_fixture(hole=80)

    def test_recommended_hole_still_requires_review(self):
        r = self.run_fixture(hole=1.02/0.0254)
        review = r['components']['J1']['mechanical_review']
        self.assertTrue(review['holes_match_recommendation'])
        self.assertTrue(review['review_required'])

    def test_overlap(self):
        self.assertFalse(self.run_fixture(r2x=310)['pass'])

    def test_wrong_pitch(self):
        self.assertFalse(self.run_fixture(pitch=90)['pass'])

    def test_unsupported_rotation(self):
        with self.assertRaises(ValueError):
            self.run_fixture(angle=90)

    def test_missing_shape(self):
        with self.assertRaises(ValueError):
            self.run_fixture(body=False)
