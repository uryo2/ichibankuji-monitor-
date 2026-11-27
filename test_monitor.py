#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Unit tests for Ichiban Kuji Lot Monitor components.
"""

import unittest
import os
import shutil
import tempfile
from core.config import DEFAULT_CONFIG
from core.filter import ItemFilter
from core.database import Database

class TestMonitorComponents(unittest.TestCase):
    def setUp(self):
        self.filter = ItemFilter(DEFAULT_CONFIG["target"])
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test.db")
        self.db = Database(self.db_path)

    def tearDown(self):
        shutil.rmtree(self.temp_dir)

    def test_filter_matching(self):
        # Exact match 1ロット
        title = "一番くじ NARUTO-ナルト- 疾風伝 サスケvsイタチ編 1ロット 未開封くじ券＋販促品付き"
        matched, reason = self.filter.is_match(title, price=64000)
        self.assertTrue(matched, f"Expected match but got: {reason}")

        # Half-width / variations
        title2 = "【予約】NARUTO ナルト 疾風伝 サスケ イタチ 1ロット フルコンプ"
        matched2, reason2 = self.filter.is_match(title2, price=60000)
        self.assertTrue(matched2, f"Expected match but got: {reason2}")

        # Carton
        title3 = "一番くじ NARUTO サスケvsイタチ カートン 未開封"
        matched3, reason3 = self.filter.is_match(title3, price=72000)
        self.assertTrue(matched3, f"Expected match but got: {reason3}")

    def test_filter_rejecting_single_prizes(self):
        # Single prize A賞 (price low)
        title = "一番くじ NARUTO サスケvsイタチ A賞 サスケ MASTERLISE フィギュア 単品"
        matched, reason = self.filter.is_match(title, price=6500)
        self.assertFalse(matched)

        # Single prize without lot keyword
        title2 = "一番くじ NARUTO サスケ イタチ B賞 フィギュア"
        matched2, reason2 = self.filter.is_match(title2, price=32000)
        self.assertFalse(matched2)

        # Price below threshold (e.g. keyholder or ticket)
        title3 = "一番くじ NARUTO サスケ イタチ ロット くじ券のみ"
        matched3, reason3 = self.filter.is_match(title3, price=2000)
        self.assertFalse(matched3)

        # Different franchise or missing keywords
        title4 = "一番くじ ワンピース ロット販売"
        matched4, reason4 = self.filter.is_match(title4, price=64000)
        self.assertFalse(matched4)

    def test_database_deduplication(self):
        test_url = "https://item.rakuten.co.jp/testshop/naruto-lot-01/"
        self.assertFalse(self.db.is_seen(test_url))

        # First record
        inserted = self.db.record_item(test_url, "楽天市場", "NARUTO サスケ イタチ 1ロット", 64000)
        self.assertTrue(inserted)
        self.assertTrue(self.db.is_seen(test_url))

        # Second record should return False (already seen)
        inserted_again = self.db.record_item(test_url, "楽天市場", "NARUTO サスケ イタチ 1ロット", 64000)
        self.assertFalse(inserted_again)

        # Fetch recent
        recent = self.db.get_recent_items()
        self.assertEqual(len(recent), 1)
        self.assertEqual(recent[0]["title"], "NARUTO サスケ イタチ 1ロット")

if __name__ == "__main__":
    unittest.main()
