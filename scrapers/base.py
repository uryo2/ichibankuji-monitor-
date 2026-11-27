import re
import ssl
import time
import random
import http.cookiejar
import urllib.request
import urllib.parse
import urllib.error
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger("IchibanKujiMonitor.Scraper")

USER_AGENTS = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_6_1) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:129.0) Gecko/20100101 Firefox/129.0",
]

def create_ssl_context():
    """Create SSL context that works reliably on macOS."""
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        pass
    try:
        return ssl._create_unverified_context()
    except AttributeError:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        return ctx

class BaseScraper:
    site_name: str = "Base"

    def __init__(self, delay_seconds: float = 2.0):
        self.delay_seconds = delay_seconds
        self.ssl_context = create_ssl_context()
        self.cookie_jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cookie_jar),
            urllib.request.HTTPSHandler(context=self.ssl_context)
        )

    def get_headers(self) -> Dict[str, str]:
        return {
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "ja,en-US;q=0.9,en;q=0.8",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1"
        }

    def fetch_html(self, url: str, max_retries: int = 2) -> Optional[str]:
        """Fetch URL content with retry and random backoff."""
        for attempt in range(max_retries + 1):
            try:
                # Politeness delay
                jitter = random.uniform(0.5, 1.5)
                time.sleep(self.delay_seconds * jitter)

                req = urllib.request.Request(url, headers=self.get_headers())
                with self.opener.open(req, timeout=25) as resp:
                    charset = resp.headers.get_content_charset() or "utf-8"
                    content = resp.read()
                    try:
                        return content.decode(charset)
                    except UnicodeDecodeError:
                        return content.decode("utf-8", errors="replace")
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    logger.debug(f"[{self.site_name}] HTTP 404 (No results found)")
                    return None
                logger.warning(f"[{self.site_name}] HTTP {e.code} on {url} (attempt {attempt + 1})")
                if e.code in (429, 503):
                    time.sleep(5 * (attempt + 1))
            except Exception as e:
                logger.warning(f"[{self.site_name}] Fetch failed for {url}: {e} (attempt {attempt + 1})")
                time.sleep(2)
        return None

    def clean_price(self, price_val: Any) -> Optional[int]:
        """Extract clean integer from price strings like '¥64,800', '64,800円', etc."""
        if price_val is None:
            return None
        if isinstance(price_val, (int, float)):
            return int(price_val)
        s = str(price_val).replace(",", "").replace("，", "").replace("￥", "").replace("¥", "").replace("円", "").strip()
        matches = re.findall(r"\d+", s)
        if matches:
            return int(matches[0])
        return None

    def search(self, query: str) -> List[Dict[str, Any]]:
        """Perform search on the target site and return raw items."""
        raise NotImplementedError
