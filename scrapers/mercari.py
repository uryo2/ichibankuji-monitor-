import re
import json
import urllib.parse
from typing import List, Dict, Any
from .base import BaseScraper, logger

class MercariScraper(BaseScraper):
    site_name = "メルカリ"

    def search(self, query: str) -> List[Dict[str, Any]]:
        encoded = urllib.parse.quote(query)
        url = f"https://jp.mercari.com/search?keyword={encoded}&status=on_sale"
        html = self.fetch_html(url)
        if not html:
            return []

        items = []

        # 1. First attempt: Parse Next.js embedded JSON data (__NEXT_DATA__)
        try:
            next_data_match = re.search(r'<script\s+id="__NEXT_DATA__"\s+type="application/json">\s*({.*?})\s*</script>', html, re.DOTALL)
            if next_data_match:
                data = json.loads(next_data_match.group(1))
                # Navigate search results in props
                page_props = data.get("props", {}).get("pageProps", {})
                search_data = page_props.get("searchData", {}) or page_props.get("items", {})
                items_list = []
                if isinstance(search_data, dict):
                    items_list = search_data.get("items", []) or []
                elif isinstance(search_data, list):
                    items_list = search_data

                for it in items_list:
                    item_id = it.get("id")
                    title = it.get("name")
                    price = it.get("price")
                    status = it.get("status")
                    # If status is on_sale (or ITEM_STATUS_ON_SALE)
                    if item_id and title:
                        if status and "trading" in str(status).lower() or "sold" in str(status).lower():
                            continue
                        item_url = f"https://jp.mercari.com/item/{item_id}"
                        items.append({
                            "title": title,
                            "url": item_url,
                            "price": self.clean_price(price),
                            "site": self.site_name
                        })
                if items:
                    return items
        except Exception as e:
            logger.debug(f"[{self.site_name}] Next.js JSON extraction skipped: {e}")

        # 2. Second attempt: BeautifulSoup
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, "html.parser")
            cells = soup.select("li[data-testid='item-cell'], div[data-testid='item-cell']")
            for cell in cells:
                link_elem = cell.select_one("a[href*='/item/m']")
                if link_elem and link_elem.get("href"):
                    rel_url = link_elem.get("href")
                    item_url = urllib.parse.urljoin("https://jp.mercari.com", rel_url.split("?")[0])
                    # Title is often in aria-label of the link or image alt
                    title = link_elem.get("aria-label", "")
                    if not title:
                        img = cell.select_one("img")
                        if img:
                            title = img.get("alt", "")
                    price_elem = cell.select_one("span[class*='number'], span[class*='price']")
                    price_text = price_elem.get_text(strip=True) if price_elem else None
                    if title and "/item/m" in item_url:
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

        # 3. Third attempt: Regex fallback
        pattern = re.compile(
            r'href=["\'](/item/(m\d+))["\'][^>]*aria-label=["\']([^"\']+)["\']',
            re.IGNORECASE
        )
        for match in pattern.finditer(html):
            item_id = match.group(2)
            label = match.group(3)
            item_url = f"https://jp.mercari.com/item/{item_id}"
            price_match = re.search(r'([0-9,]+)\s*円', label)
            price = self.clean_price(price_match.group(1)) if price_match else None
            clean_title = re.sub(r'([0-9,]+)\s*円.*$', '', label).strip() or label
            items.append({
                "title": clean_title,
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
