"""Malformed model output must not be recorded as a successful no-match batch."""

import os
import unittest
from unittest.mock import patch

with patch.dict(os.environ, {'LITELLM_LOCAL_MODEL_COST_MAP': 'True'}):
    from trendradar.ai.filter import AIFilter


class AIFilterResponseTests(unittest.TestCase):
    def setUp(self):
        self.filter = AIFilter.__new__(AIFilter)
        self.filter.debug = False
        self.titles = [{'id': 1, 'title': 'A technology headline'}]
        self.tags = [{'id': 2, 'tag': '科技'}]

    def test_explicit_empty_array_is_a_valid_no_match(self):
        self.assertEqual(self.filter._parse_classify_response('[]', self.titles, self.tags), [])

    def test_invalid_output_is_not_a_no_match(self):
        for response in ['', 'not JSON', '[{"id": 1,]', '{"results": []}']:
            with self.subTest(response=response), self.assertRaises(ValueError):
                self.filter._parse_classify_response(response, self.titles, self.tags)


if __name__ == '__main__':
    unittest.main()
