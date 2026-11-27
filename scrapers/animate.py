import re
import urllib.parse
from typing import List, Dict, Any
from .base import BaseScraper, logger

class AnimateScraper(BaseScraper):
    site_name = "アニメイト通販"

    def search(self, query: str) -> List[Dict[str, Any]]:
        encoded = urllib.parse.quote(query)
        url = f"https://www.animate-onlineshop.jp/products/list.php?name={encoded}"
        html = self.fetch_html(url)
        if not html:
            return []

        # Animate uses a Queue-it / JS challenge. If challenged, log and return empty.
        if "nocookies" in html or "Queue-it" in html:
            logger.debug(f"[{self.site_name}] JS challenge encountered (Animate bot protection).")
            return []

        items = []
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, "html.parser")
            cards = soup.select(".item_list li, .product_item, .list_item")
            for card in cards:
                title_elem = card.select_one(".item_title a, a[href*='/pn/']")
                price_elem = card.select_one(".price, .item_price")
                if title_elem and title_elem.get("href"):
                    title = title_elem.get_text(strip=True)
                    rel_url = title_elem.get("href")
                    item_url = urllib.parse.urljoin("https://www.animate-onlineshop.jp", rel_url.split("?")[0])
                    price_text = price_elem.get_text(strip=True) if price_elem else None
                    if title and "/pn/" in item_url:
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
        pattern = re.compile(r'<a\s+[^>]*href=["\'](/pn/[^"\']+)["\'][^>]*>(.*?)</a>', re.IGNORECASE | re.DOTALL)
        for match in pattern.finditer(html):
            rel_url = match.group(1).split("?")[0]
            item_url = urllib.parse.urljoin("https://www.animate-onlineshop.jp", rel_url)
            inner_text = re.sub(r'<[^>]+>', '', match.group(2)).strip()
            if len(inner_text) > 8:
                start_pos = match.end()
                window = html[start_pos:start_pos + 400]
                price_match = re.search(r'([0-9,]+)\s*円', window)
                price = self.clean_price(price_match.group(1)) if price_match else None
                items.append({
                    "title": inner_text,
                    "url": item_url,
                    "price": price,
                    "site": self.site_name
                })

        seen = set()
        unique = []
        for it in items:
            if it["url"] not in seen:
                seen.add(it["url"])
                unique.append(it)
        return unique
