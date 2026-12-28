import json
from pathlib import Path
import sys
import unittest

SKILL = Path(__file__).resolve().parents[1]/'.agents/skills/aieda-design'
sys.path.insert(0, str(SKILL/'scripts/divider'))
from plan import plan


class DividerPlanTests(unittest.TestCase):
    def setUp(self):
        self.spec = json.loads((SKILL/'references/divider-spec.example.json').read_text(encoding='utf8'))
        self.catalog = json.loads((SKILL/'references/divider-catalog.example.json').read_text(encoding='utf8'))

    def test_loaded_example_and_bounds(self):
        result = plan(self.spec, self.catalog)
        self.assertEqual(result['top']['part'], 'C23186')
        self.assertEqual(result['bottom']['part'], 'C25804')
        self.assertLess(result['output_min_v'], result['nominal_v'])
        self.assertGreater(result['output_max_v'], result['nominal_v'])
        self.assertLess(result['worst_error_pct'], self.spec['max_error_pct'])

    def test_impossible_error_is_rejected(self):
        self.spec['max_error_pct'] = 0.01
        with self.assertRaises(ValueError):
            plan(self.spec, self.catalog)

    def test_power_and_voltage_limits_are_enforced(self):
        for field, value in [('Power(Watts)', '0.001mW'), ('Voltage-Supply(Max)', '0.1V')]:
            catalog = json.loads(json.dumps(self.catalog))
            for row in catalog:
                row['specs'][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                plan(self.spec, catalog)

    def test_invalid_inputs_and_catalog(self):
        for field, value in [('vin_min', -1), ('vin_max', 4), ('load_ohm', 0), ('power_fraction', 2)]:
            spec = dict(self.spec, **{field: value})
            with self.subTest(field=field), self.assertRaises(ValueError):
                plan(spec, self.catalog)
        with self.assertRaises(ValueError):
            plan(self.spec, self.catalog + [self.catalog[0]])

    def test_unloaded_divider(self):
        spec = dict(vin_min=5, vin_max=5, target_v=2.5, max_error_pct=2,
                    load_ohm=None, power_fraction=0.5)
        self.assertAlmostEqual(plan(spec, self.catalog)['nominal_v'], 2.5)
