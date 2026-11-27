import re
import urllib.parse
from typing import List, Dict, Any
from .base import BaseScraper, logger

class SurugayaScraper(BaseScraper):
    site_name = "駿河屋"

    def search(self, query: str) -> List[Dict[str, Any]]:
        encoded = urllib.parse.quote(query)
        url = f"https://www.suruga-ya.jp/search?search_word={encoded}&searchbox=1"
        html = self.fetch_html(url)
        if not html:
            return []

        items = []
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, "html.parser")
            cards = soup.select(".item, .item_box, .search_result_item, .item-detail")
            for card in cards:
                title_elem = card.select_one(".title a, h3 a, a[href*='/product/detail/'], a[href*='/product_detail/']")
                price_elem = card.select_one(".price, .price_text, span.text-price")
                if title_elem and title_elem.get("href"):
                    title = title_elem.get_text(strip=True)
                    rel_url = title_elem.get("href")
                    item_url = urllib.parse.urljoin("https://www.suruga-ya.jp", rel_url.split("?")[0])
                    price_text = price_elem.get_text(strip=True) if price_elem else None
                    if title and "/product" in item_url:
                        items.append({
                            "title": title,
                            "url": item_url,
                            "price": self.clean_price(price_text),
                            "site": self.site_name
                        })
            if items:
                return items
        except ImportError:
            pass

        # Regex fallback
        pattern = re.compile(
            r'<a\s+[^>]*href=["\'](/product(?:_detail|/detail)/[^"\']+)["\'][^>]*>(.*?)</a>',
            re.IGNORECASE | re.DOTALL
        )
        for match in pattern.finditer(html):
            rel_url = match.group(1).split("?")[0]
            item_url = urllib.parse.urljoin("https://www.suruga-ya.jp", rel_url)
            inner_text = re.sub(r'<[^>]+>', '', match.group(2)).strip()
            if len(inner_text) > 8 and not any(x in inner_text for x in ["カート", "お気に入り", "詳細"]):
                start_pos = match.end()
                window = html[start_pos:start_pos + 600]
                price_match = re.search(r'([0-9,]+)\s*円', window)
                price = self.clean_price(price_match.group(1)) if price_match else None
                items.append({
                    "title": inner_text,
                    "url": item_url,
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
