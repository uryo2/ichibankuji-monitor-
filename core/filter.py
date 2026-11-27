import re
import unicodedata
import logging
from typing import Dict, Any, Tuple

logger = logging.getLogger("IchibanKujiMonitor.Filter")

def normalize_text(text: str) -> str:
    """Normalize text: NFKC normalization, lowercase."""
    if not text:
        return ""
    return unicodedata.normalize("NFKC", text).lower()

class ItemFilter:
    def __init__(self, target_config: Dict[str, Any]):
        self.must_include_groups = [
            [normalize_text(k) for k in group]
            for group in target_config.get("must_include_groups", [])
        ]
        self.lot_keywords = [
            normalize_text(k) for k in target_config.get("lot_keywords", [])
        ]
        self.exclude_keywords = [
            normalize_text(k) for k in target_config.get("exclude_keywords", [])
        ]
        self.min_price = target_config.get("min_price")
        self.max_price = target_config.get("max_price")

    def is_match(self, title: str, price: Any = None) -> Tuple[bool, str]:
        """
        Evaluate whether an item matches the target lot sales criteria.
        Returns (is_match, reason).
        """
        norm_title = normalize_text(title)

        # 1. Must include groups (e.g. NARUTO/ナルト, AND サスケ, AND イタチ)
        for group in self.must_include_groups:
            if not any(k in norm_title for k in group):
                return False, f"Missing required keyword group: {group}"

        # 2. Lot keywords or High Price check
        has_lot_keyword = any(k in norm_title for k in self.lot_keywords) if self.lot_keywords else False

        # Check if single prize indicator (e.g., "a賞", "b賞", "ラストワン賞のみ") exists without overall lot indicators
        single_prize_match = re.search(r'\b[a-z]賞', norm_title) or "ラストワン賞のみ" in norm_title
        has_full_set_keyword = any(k in norm_title for k in ["ロット", "1ロット", "カートン", "全種", "全賞", "フルコンプ", "全アソート", "全80", "80点", "80個", "まとめ売り"])

        if single_prize_match and not has_full_set_keyword:
            return False, "Specific single prize detected (e.g. A賞/B賞) without lot keywords"

        # If the item has a high price (>= min_price), it is virtually guaranteed to be a lot/bulk set
        is_high_price = (
            price is not None
            and isinstance(price, (int, float))
            and self.min_price is not None
            and price >= self.min_price
        )

        if not has_lot_keyword and not is_high_price:
            return False, "Does not contain lot/carton keyword and price is not in lot range"

        # 3. Excluded keywords check
        is_explicit_lot = "1ロット" in norm_title or "全ロット" in norm_title or "1カートン" in norm_title
        for excl in self.exclude_keywords:
            if excl in norm_title:
                # Do not bypass exclusion for '中古' or '開封' even if 'ロット' is written
                if is_explicit_lot and excl not in ["中古", "開封"]:
                    continue
                return False, f"Contains excluded keyword: '{excl}'"

        # 4. Price check
        if price is not None and isinstance(price, (int, float)) and price > 0:
            if self.min_price is not None and price < self.min_price:
                return False, f"Price ¥{price:,} is below minimum ¥{self.min_price:,} (likely individual prize)"
            if self.max_price is not None and price > self.max_price:
                return False, f"Price ¥{price:,} exceeds maximum ¥{self.max_price:,}"

        return True, "Match"
