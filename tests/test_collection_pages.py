"""Unmatched and older collected items remain inspectable without publishing databases."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from scripts.collection_pages import archive_collection, publish_collection
from trendradar.storage.base import RSSData, RSSItem
from trendradar.storage.local import LocalStorageBackend


class CollectionPagesTests(unittest.TestCase):
    def test_failed_request_is_not_reported_as_zero_keyword_matches(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'config').mkdir()
            (root / 'config/frequency_words.txt').write_text('quantum\n')
            output = root / 'public'
            output.mkdir()
            backend = LocalStorageBackend(str(root / 'output'))
            try:
                backend.save_rss_data(RSSData(date=datetime.now(timezone.utc).strftime('%Y-%m-%d'), crawl_time='12:00', items={}, id_to_name={'down': 'Unavailable feed'}, failed_ids=['down']))
            finally:
                backend.cleanup()
            data = publish_collection(root, output, {'rss': {'feeds': [{'id': 'down', 'name': 'Unavailable feed'}]}}, '', lambda body: body)
            self.assertEqual(data['sources'][0]['status'], 'failed')
            self.assertIn('本轮请求失败', (output / 'all/index.html').read_text())

    def test_raw_items_survive_projection_and_counts_explain_filtering(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'config').mkdir()
            (root / 'config/frequency_words.txt').write_text('[WORD_GROUPS]\nquantum\n')
            output = root / 'public'
            output.mkdir()
            now = datetime.now(timezone.utc)
            backend = LocalStorageBackend(str(root / 'output'))
            items = [RSSItem(title=title, feed_id='test', url=url, published_at=date.isoformat()) for title, url, date in [
                ('Quantum hardware', 'https://example.com/one', now),
                ('An unrelated headline', 'https://example.com/two', now),
                ('Quantum archive', 'javascript:unsafe()', now - timedelta(days=10)),
            ]]
            try:
                backend.save_rss_data(RSSData(date=now.strftime('%Y-%m-%d'), crawl_time='12:00', items={'test': items}))
            finally:
                backend.cleanup()
            config = {'platforms': {'sources': []}, 'rss': {'feeds': [{'id': 'test', 'name': 'Test feed'}, {'id': 'off', 'name': 'Disabled', 'enabled': False}], 'freshness_filter': {'enabled': True, 'max_age_days': 1}}}
            data = publish_collection(root, output, config, '', lambda body: body)
            source = data['sources'][0]
            self.assertEqual((source['raw_count'], source['fresh_count'], source['matched_count']), (3, 2, 1))
            self.assertEqual(source['status'], 'success')
            self.assertEqual(data['sources'][1]['status'], 'disabled')
            self.assertEqual(source['items'][2]['url'], '')
            page = (output / 'all/index.html').read_text()
            self.assertIn('An unrelated headline', page)
            self.assertIn('超过 1 天显示窗口', page)
            self.assertNotIn('javascript:unsafe', page)
            self.assertFalse(list(output.rglob('*.db')))
            serialized = json.loads((output / 'collection.json').read_text())
            self.assertNotIn('summary', serialized['sources'][0]['items'][0])
            (root / 'output/news').mkdir()
            (root / 'output/news/2025-01-01.db').write_text('upstream-example')
            (root / 'output/private.env').write_text('secret')
            (root / 'output/index.html').write_text('<html>report</html>')
            archive = archive_collection(root, output, data)
            self.assertEqual({path.relative_to(archive).as_posix() for path in archive.rglob('*') if path.is_file()}, {f'rss/{now.strftime("%Y-%m-%d")}.db', 'report.html', 'collection.json'})


if __name__ == '__main__':
    unittest.main()
