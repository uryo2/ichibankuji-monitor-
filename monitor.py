#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
一番くじ NARUTO-ナルト- 疾風伝 サスケvsイタチ編
ロット販売 ネット監視・通知システム
"""

import sys
import os
import time
import signal
import random
import logging
import argparse
from datetime import datetime

# Add script directory to sys.path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.config import load_config
from core.database import Database
from core.filter import ItemFilter
from core.notifier import Notifier
from scrapers import (
    RakutenScraper,
    YahooShoppingScraper,
    AmazonScraper,
    SurugayaScraper,
    MercariScraper,
    AnimateScraper
)

# Setup Logging
def setup_logging(verbose: bool = False):
    log_dir = os.path.join(BASE_DIR, "data")
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, "monitor.log")

    level = logging.DEBUG if verbose else logging.INFO
    formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.setLevel(level)

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.INFO)

    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)

logger = logging.getLogger("IchibanKujiMonitor.Main")

class IchibanKujiMonitor:
    def __init__(self, config_path: str = None, interval_override: int = None):
        self.config = load_config(config_path)
        self.target = self.config.get("target", {})
        self.monitoring_cfg = self.config.get("monitoring", {})

        self.interval = interval_override or self.monitoring_cfg.get("interval_seconds", 300)
        self.delay = self.monitoring_cfg.get("request_delay_seconds", 3.0)

        self.db = Database()
        self.filter = ItemFilter(self.target)
        self.notifier = Notifier(self.config)

        # Initialize scrapers
        enabled = self.monitoring_cfg.get("enabled_sites", {})
        self.scrapers = []
        if enabled.get("rakuten", True):
            self.scrapers.append(RakutenScraper(self.delay))
        if enabled.get("yahoo", True):
            self.scrapers.append(YahooShoppingScraper(self.delay))
        if enabled.get("amazon", True):
            self.scrapers.append(AmazonScraper(self.delay))
        if enabled.get("surugaya", True):
            self.scrapers.append(SurugayaScraper(self.delay))
        if enabled.get("animate", True):
            self.scrapers.append(AnimateScraper(self.delay))
        if enabled.get("mercari", True):
            self.scrapers.append(MercariScraper(self.delay))

        self.running = True
        signal.signal(signal.SIGINT, self._handle_exit)
        signal.signal(signal.SIGTERM, self._handle_exit)

    def _handle_exit(self, signum, frame):
        logger.info("Shutdown signal received. Stopping monitor gracefully...")
        self.running = False

    def run_cycle(self) -> int:
        """Run a single check across all scrapers and queries. Returns number of new items found."""
        queries = self.target.get("search_queries", [])
        target_name = self.target.get("name", "一番くじ")
        logger.info(f"=== 監視巡回開始: 対象「{target_name}」 (サイト数: {len(self.scrapers)}, クエリ数: {len(queries)}) ===")

        new_items_count = 0

        for scraper in self.scrapers:
            if not self.running:
                break
            for query in queries:
                if not self.running:
                    break
                logger.info(f"[{scraper.site_name}] 検索中: 「{query}」")
                try:
                    raw_items = scraper.search(query)
                except Exception as e:
                    logger.error(f"[{scraper.site_name}] 検索エラー ({query}): {e}")
                    continue

                for item in raw_items:
                    url = item.get("url")
                    title = item.get("title", "")
                    price = item.get("price")
                    site = item.get("site", scraper.site_name)

                    if not url or not title:
                        continue

                    # Check if already seen
                    if self.db.is_seen(url):
                        continue

                    # Filter validation
                    is_match, reason = self.filter.is_match(title, price)
                    if not is_match:
                        logger.debug(f"スキップ (不一致: {reason}): {title} [{site}]")
                        continue

                    # We found a legitimate lot sale!
                    price_str = f"¥{price:,}" if price else "価格不明"
                    logger.warning(f"🎯【ロット販売を検知！】 [{site}] {title} ({price_str}) URL: {url}")

                    # Notify
                    notified = self.notifier.notify(item)
                    if notified:
                        logger.info(f"通知を送信しました: {title}")
                    else:
                        logger.warning(f"通知の送信に失敗したか、有効な通知先がありません。")

                    # Record in DB so we never notify twice
                    self.db.record_item(url, site, title, price)
                    new_items_count += 1

        logger.info(f"=== 監視巡回終了: 新規検知ロット {new_items_count} 件 ===")
        return new_items_count

    def start_loop(self):
        """Continuous monitoring loop."""
        logger.info(f"ロット監視システムを起動しました。チェック間隔: {self.interval}秒")
        target_name = self.target.get("name")
        print(f"\n=======================================================")
        print(f"  一番くじ ロット監視システム 稼働中")
        print(f"  対象: {target_name}")
        print(f"  監視サイト: {[s.site_name for s in self.scrapers]}")
        print(f"  チェック間隔: {self.interval}秒毎")
        print(f"  停止するには Ctrl + C を押してください")
        print(f"=======================================================\n")

        while self.running:
            start_time = time.time()
            try:
                self.run_cycle()
            except Exception as e:
                logger.error(f"巡回中に予期せぬエラーが発生しました: {e}", exc_info=True)

            if not self.running:
                break

            # Add small jitter to interval (e.g. +/- 10%)
            jitter = random.uniform(0.9, 1.1)
            sleep_time = max(10, int(self.interval * jitter))
            logger.info(f"次の巡回まで待機します ({sleep_time}秒後)...")

            # Sleep in 1-second chunks so signal handles immediately
            for _ in range(sleep_time):
                if not self.running:
                    break
                time.sleep(1)

        logger.info("ロット監視システムを終了しました。")

def main():
    parser = argparse.ArgumentParser(description="一番くじ NARUTO サスケvsイタチ編 ロット監視システム")
    parser.add_argument("--config", "-c", type=str, default=None, help="設定ファイル(config.json)のパス")
    parser.add_argument("--once", action="store_true", help="1回だけ巡回を実行して終了する")
    parser.add_argument("--test-notify", action="store_true", help="テスト通知を送信して確認する")
    parser.add_argument("--interval", "-i", type=int, default=None, help="監視間隔（秒）を上書き指定")
    parser.add_argument("--verbose", "-v", action="store_true", help="詳細なデバッグログを出力する")

    args = parser.parse_args()
    setup_logging(args.verbose)

    if args.test_notify:
        cfg = load_config(args.config)
        notifier = Notifier(cfg)
        print("テスト通知を送信しています...")
        res = notifier.send_test_notification()
        for ch, ok in res.items():
            print(f" - [{ch}]: {'成功' if ok else '失敗'}")
        sys.exit(0)

    monitor = IchibanKujiMonitor(config_path=args.config, interval_override=args.interval)

    if args.once:
        monitor.run_cycle()
    else:
        monitor.start_loop()

if __name__ == "__main__":
    main()
