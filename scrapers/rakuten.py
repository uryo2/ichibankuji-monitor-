import re
import urllib.parse
from typing import List, Dict, Any
from .base import BaseScraper, logger

class RakutenScraper(BaseScraper):
    site_name = "楽天市場"

    def search(self, query: str) -> List[Dict[str, Any]]:
        encoded = urllib.parse.quote(query)
        # s=4 ensures newest items are shown first, avoiding burying in older search results
        url = f"https://search.rakuten.co.jp/search/mall/{encoded}/?s=4"
        html = self.fetch_html(url)
        if not html:
            return []

        items = []
        # Try BeautifulSoup if available
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, "html.parser")
            cards = soup.select(".searchresultitem, .dui-card.searchresultitem, div[data-track-itemid]")
            for card in cards:
                title_elem = card.select_one(".title a, .title-link, h2 a, a[title]")
                price_elem = card.select_one(".price, .price--, span[class*='price']")
                if title_elem and title_elem.get("href"):
                    title = title_elem.get("title") or title_elem.get_text(strip=True)
                    item_url = title_elem.get("href")
                    price_text = price_elem.get_text(strip=True) if price_elem else None
                    if title and item_url:
                        items.append({
                            "title": title,
                            "url": item_url.split("?")[0], # clean tracking
                            "price": self.clean_price(price_text),
                            "site": self.site_name
                        })
            if items:
                return items
        except ImportError:
            pass

        # Regex / standard parser fallback
        # Match Rakuten item card blocks or links
        # href="https://item.rakuten.co.jp/SHOP/ITEM/"
        pattern = re.compile(
            r'<a\s+[^>]*href=["\'](https://item\.rakuten\.co\.jp/[^"\']+)["\'][^>]*>(.*?)</a>',
            re.IGNORECASE | re.DOTALL
        )
        for match in pattern.finditer(html):
            link = match.group(1).split("?")[0]
            inner_text = re.sub(r'<[^>]+>', '', match.group(2)).strip()
            if len(inner_text) > 10 and not any(x in inner_text for x in ["レビュー", "ショップ名", "クーポン"]):
                # Look for price near this item in a window of 500 chars
                start_pos = match.end()
                window = html[start_pos:start_pos + 600]
                price_match = re.search(r'([0-9,]+)\s*円', window)
                price = self.clean_price(price_match.group(1)) if price_match else None
                items.append({
                    "title": inner_text,
                    "url": link,
                    "price": price,
                    "site": self.site_name
                })

        # Deduplicate within this search by URL
        seen_urls = set()
        unique_items = []
        for it in items:
            if it["url"] not in seen_urls:
                seen_urls.add(it["url"])
                unique_items.append(it)

        logger.debug(f"[{self.site_name}] Found {len(unique_items)} raw items for query '{query}'")
        return unique_items
