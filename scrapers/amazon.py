import re
import urllib.parse
from typing import List, Dict, Any
from .base import BaseScraper, logger

class AmazonScraper(BaseScraper):
    site_name = "Amazon.co.jp"

    def get_headers(self) -> Dict[str, str]:
        headers = super().get_headers()
        headers["Accept-Language"] = "ja-JP,ja;q=0.9,en-US;q=0.8,en;q=0.7"
        headers["Rtt"] = "50"
        return headers

    def search(self, query: str) -> List[Dict[str, Any]]:
        encoded = urllib.parse.quote_plus(query)
        url = f"https://www.amazon.co.jp/s?k={encoded}"
        html = self.fetch_html(url)
        if not html:
            return []

        items = []
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, "html.parser")
            results = soup.select("div[data-component-type='s-search-result']")
            for res in results:
                title_elem = res.select_one("h2 a span, h2 span")
                link_elem = res.select_one("h2 a")
                price_elem = res.select_one("span.a-price-whole")
                if title_elem and link_elem and link_elem.get("href"):
                    title = title_elem.get_text(strip=True)
                    rel_url = link_elem.get("href")
                    # Clean Amazon URL to canonical /dp/ASIN
                    asin_match = re.search(r'/dp/([A-Z0-9]{10})', rel_url)
                    if asin_match:
                        item_url = f"https://www.amazon.co.jp/dp/{asin_match.group(1)}"
                    else:
                        item_url = urllib.parse.urljoin("https://www.amazon.co.jp", rel_url.split("?")[0])

                    price_text = price_elem.get_text(strip=True) if price_elem else None
                    if title:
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

        # Regex fallback for Amazon product items
        # Match ASIN links
        asin_pattern = re.compile(r'href=["\'](/[^"\']*?/dp/([A-Z0-9]{10})[^"\']*)["\']', re.IGNORECASE)
        for match in asin_pattern.finditer(html):
            asin = match.group(2)
            item_url = f"https://www.amazon.co.jp/dp/{asin}"
            # Search nearby text for title
            start_pos = match.start()
            window = html[max(0, start_pos - 300):min(len(html), start_pos + 400)]
            title_match = re.search(r'<span[^>]*class="[^"]*a-text-normal[^"]*"[^>]*>(.*?)</span>', window, re.DOTALL)
            price_match = re.search(r'class="a-price-whole">([0-9,]+)<', window)
            if title_match:
                title = re.sub(r'<[^>]+>', '', title_match.group(1)).strip()
                price = self.clean_price(price_match.group(1)) if price_match else None
                if title:
                    items.append({
                        "title": title,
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
