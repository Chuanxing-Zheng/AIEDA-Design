import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '.agents/skills/aieda-design/scripts'))
from cli_result import decode_result, UncertainExecution


class CliResultTests(unittest.TestCase):
    def test_success(self):
        self.assertEqual(decode_result('{"ok":true,"value":3}', 0, '', 'test'), 3)

    def test_timeout_preserves_unknown_state(self):
        raw = json.dumps({'ok': False, 'error': {'code': 'REQUEST_TIMEOUT',
                         'cause': {'executionState': 'UNKNOWN_OR_STILL_RUNNING'}}})
        with self.assertRaises(UncertainExecution):
            decode_result(raw, 1, '', 'invoke')

    def test_unknown_state_without_timeout(self):
        raw = json.dumps({'ok': False, 'error': {'code': 'OTHER',
                         'cause': {'executionState': 'UNKNOWN_OR_STILL_RUNNING'}}})
        with self.assertRaises(UncertainExecution):
            decode_result(raw, 1, '', 'invoke')

    def test_missing_or_invalid_response_is_uncertain(self):
        for raw in ('', 'not json', '{}', 'null'):
            with self.subTest(raw=raw), self.assertRaises(UncertainExecution):
                decode_result(raw, 1, '', 'invoke')

    def test_completed_error_is_reported(self):
        raw = '{"ok":false,"error":{"code":"EXECUTION_ERROR","message":"bad input"}}'
        with self.assertRaises(RuntimeError) as error:
            decode_result(raw, 1, '', 'invoke')
        self.assertNotIsInstance(error.exception, UncertainExecution)
