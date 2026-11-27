import os
import sys
import copy
import json
import logging

logger = logging.getLogger("IchibanKujiMonitor.Config")

DEFAULT_CONFIG = {
    "target": {
        "name": "一番くじ NARUTO-ナルト- 疾風伝 サスケvsイタチ編",
        "search_queries": [
            "一番くじ NARUTO サスケ イタチ ロット",
            "一番くじ NARUTO サスケvsイタチ ロット",
            "NARUTO 疾風伝 サスケ イタチ 1ロット",
            "NARUTO サスケ イタチ カートン"
        ],
        "must_include_groups": [
            ["NARUTO", "ナルト"],
            ["サスケ"],
            ["イタチ"]
        ],
        "lot_keywords": [
            "ロット", "1ロット", "1 ロット", "カートン", "全種", "フルコンプ", "全アソート", "まとめ売り"
        ],
        "exclude_keywords": [
            "単品", "バラ売り", "アクスタのみ", "タオルのみ", "下位賞のみ", "キーホルダーのみ", "クリアファイルのみ"
        ],
        "min_price": 25000,
        "max_price": 150000
    },
    "monitoring": {
        "interval_seconds": 300,
        "request_delay_seconds": 3.0,
        "enabled_sites": {
            "rakuten": True,
            "yahoo": True,
            "amazon": True,
            "surugaya": True,
            "animate": True,
            "mercari": False
        }
    },
    "notifications": {
        "macos_desktop": True,
        "discord_webhook_url": "",
        "gmail_sender": "",
        "gmail_app_password": "",
        "gmail_recipient": "",
        "slack_webhook_url": "",
        "line_channel_access_token": "",
        "line_user_id": ""
    }
}

def load_config(config_path: str = None) -> dict:
    """Load configuration from config.json (or config.yaml if available)."""
    if config_path is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        json_path = os.path.join(base_dir, "config.json")
        yaml_path = os.path.join(base_dir, "config.yaml")
        if os.path.exists(json_path):
            config_path = json_path
        elif os.path.exists(yaml_path):
            config_path = yaml_path
        else:
            config_path = json_path

    merged = copy.deepcopy(DEFAULT_CONFIG)

    if not os.path.exists(config_path):
        logger.warning(f"Config file not found at {config_path}. Using default configuration.")
    else:
        try:
            if config_path.endswith(".yaml") or config_path.endswith(".yml"):
                try:
                    import yaml
                    with open(config_path, "r", encoding="utf-8") as f:
                        data = yaml.safe_load(f)
                except ImportError:
                    logger.error("PyYAML is not installed. Please use config.json or install pyyaml.")
                    data = {}
            else:
                with open(config_path, "r", encoding="utf-8") as f:
                    data = json.load(f)

            for key in ["target", "monitoring", "notifications"]:
                if key in data:
                    merged[key].update(data[key])
        except Exception as e:
            logger.error(f"Failed to read config file {config_path}: {e}")

    # Environment variable overrides (for GitHub Actions Secrets / CI)
    env_discord = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    if env_discord:
        merged["notifications"]["discord_webhook_url"] = env_discord

    env_slack = os.environ.get("SLACK_WEBHOOK_URL", "").strip()
    if env_slack:
        merged["notifications"]["slack_webhook_url"] = env_slack

    # Automatically disable macOS desktop notifications on non-macOS environments (e.g. GitHub Actions Linux)
    if sys.platform != "darwin":
        merged["notifications"]["macos_desktop"] = False

    return merged
