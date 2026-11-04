"""English technology titles previously missing from the Chinese default rules."""

from pathlib import Path
import unittest

from trendradar.core.frequency import load_frequency_words, matches_word_groups


class TechnologyKeywordTests(unittest.TestCase):
    def test_english_technology_headlines_and_word_boundaries(self):
        groups, filters, global_filters = load_frequency_words(str(Path(__file__).parents[1] / 'config/frequency_words.txt'))
        for title in ['The Internals of PostgreSQL', 'Giant canyon on Mars is still tectonically active', 'A UEFI bootkit infects patched machines', 'New semiconductor manufacturing process', 'LLM inference on a small device']:
            with self.subTest(title=title):
                self.assertTrue(matches_word_groups(title, groups, filters, global_filters))
        for title in ['An art exhibition opens downtown', 'A rusty garden decoration']:
            with self.subTest(title=title):
                self.assertFalse(matches_word_groups(title, groups, filters, global_filters))


if __name__ == '__main__':
    unittest.main()
