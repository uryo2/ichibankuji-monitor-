import re
import urllib.parse
from typing import List, Dict, Any
from .base import BaseScraper, logger

class YahooShoppingScraper(BaseScraper):
    site_name = "Yahoo!ショッピング"

    def search(self, query: str) -> List[Dict[str, Any]]:
        encoded = urllib.parse.quote(query)
        url = f"https://shopping.yahoo.co.jp/search?p={encoded}"
        html = self.fetch_html(url)
        if not html:
            return []

        items = []
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, "html.parser")
            cards = soup.select("li[class*='SearchResult_item'], div[class*='SearchResult_item'], li[data-item-id]")
            for card in cards:
                title_elem = card.select_one("a[class*='title'], h2 a, a[title]")
                price_elem = card.select_one("span[class*='Price_value'], span[class*='price']")
                if title_elem and title_elem.get("href"):
                    title = title_elem.get("title") or title_elem.get_text(strip=True)
                    item_url = title_elem.get("href")
                    price_text = price_elem.get_text(strip=True) if price_elem else None
                    if title and item_url and "shopping.yahoo.co.jp" in item_url:
                        items.append({
                            "title": title,
                            "url": item_url.split("?")[0],
                            "price": self.clean_price(price_text),
                            "site": self.site_name
                        })
            if items:
                return items
        except ImportError:
            pass

        # Regex fallback
        pattern = re.compile(
            r'<a\s+[^>]*href=["\'](https://store\.shopping\.yahoo\.co\.jp/[^"\']+)["\'][^>]*>(.*?)</a>',
            re.IGNORECASE | re.DOTALL
        )
        for match in pattern.finditer(html):
            link = match.group(1).split("?")[0]
            inner_text = re.sub(r'<[^>]+>', '', match.group(2)).strip()
            if len(inner_text) > 10:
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

        seen_urls = set()
        unique_items = []
        for it in items:
            if it["url"] not in seen_urls:
                seen_urls.add(it["url"])
                unique_items.append(it)

        logger.debug(f"[{self.site_name}] Found {len(unique_items)} raw items for query '{query}'")
        return unique_items
