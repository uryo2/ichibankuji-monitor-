import os
import json
import ssl
import smtplib
import subprocess
import urllib.request
import urllib.error
import datetime
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Any

logger = logging.getLogger("IchibanKujiMonitor.Notifier")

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

class Notifier:
    def __init__(self, config: Dict[str, Any]):
        self.config = config.get("notifications", {})
        self.macos_desktop = self.config.get("macos_desktop", True)
        self.discord_webhook = self.config.get("discord_webhook_url", "").strip()
        self.slack_webhook = self.config.get("slack_webhook_url", "").strip()
        self.line_token = self.config.get("line_channel_access_token", "").strip()
        self.line_user_id = self.config.get("line_user_id", "").strip()
        self.gmail_sender = self.config.get("gmail_sender", "").strip()
        self.gmail_app_password = self.config.get("gmail_app_password", "").strip()
        self.gmail_recipient = self.config.get("gmail_recipient", "").strip()
        self.ssl_context = create_ssl_context()

    def notify(self, item: Dict[str, Any]) -> bool:
        """Send notification to all enabled channels."""
        success = False
        title = item.get("title", "")
        url = item.get("url", "")
        price = item.get("price")
        site = item.get("site", "")
        price_str = f"¥{price:,}" if (price and price > 0) else "価格情報なし (要確認)"

        # 1. macOS Notification
        if self.macos_desktop:
            if self._send_macos(site, title, price_str):
                success = True

        # 2. Discord Webhook
        if self.discord_webhook:
            if self._send_discord(site, title, price_str, url):
                success = True

        # 3. Gmail Notification
        if self.gmail_sender and self.gmail_app_password:
            if self._send_gmail(site, title, price_str, url):
                success = True

        # 4. Slack Webhook
        if self.slack_webhook:
            if self._send_slack(site, title, price_str, url):
                success = True

        # 5. LINE Messaging API
        if self.line_token and self.line_user_id:
            if self._send_line(site, title, price_str, url):
                success = True

        return success

    def _send_macos(self, site: str, title: str, price_str: str) -> bool:
        try:
            # Escape double quotes and backslashes for AppleScript
            clean_title = title.replace("\\", "\\\\").replace('"', '\\"')
            if len(clean_title) > 60:
                clean_title = clean_title[:57] + "..."
            clean_sub = f"[{site}] {price_str}".replace("\\", "\\\\").replace('"', '\\"')
            script = f'display notification "{clean_title}" with title "【ロット販売検知】一番くじ" subtitle "{clean_sub}" sound name "Glass"'
            subprocess.run(["osascript", "-e", script], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            logger.info("Sent macOS desktop notification.")
            return True
        except Exception as e:
            logger.warning(f"Failed to send macOS desktop notification: {e}")
            return False

    def _send_discord(self, site: str, title: str, price_str: str, url: str) -> bool:
        try:
            payload = {
                "content": "🚨 **【一番くじロット販売 検知アラート！】** 🚨\n「NARUTO-ナルト- 疾風伝 サスケvsイタチ編」のロット販売が検知されました！",
                "embeds": [
                    {
                        "title": title[:250],
                        "url": url,
                        "color": 16734208, # Vibrant Orange / Red
                        "fields": [
                            {"name": "販売サイト / ショップ", "value": site, "inline": True},
                            {"name": "販売価格", "value": price_str, "inline": True},
                            {"name": "商品リンク", "value": f"[商品ページを開く]({url})", "inline": False}
                        ],
                        "footer": {"text": "一番くじ NARUTO ロット監視システム"},
                        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat()
                    }
                ]
            }
            req = urllib.request.Request(
                self.discord_webhook,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json", "User-Agent": "IchibanKujiMonitor/1.0"}
            )
            with urllib.request.urlopen(req, timeout=10, context=self.ssl_context) as resp:
                if resp.status in (200, 204):
                    logger.info("Sent Discord webhook notification successfully.")
                    return True
                logger.warning(f"Discord responded with status {resp.status}")
                return False
        except Exception as e:
            logger.error(f"Failed to send Discord webhook: {e}")
            return False

    def _send_slack(self, site: str, title: str, price_str: str, url: str) -> bool:
        try:
            payload = {
                "text": f"🚨 *一番くじロット販売 検知アラート！*\n*【{site}】* <{url}|{title}>\n価格: {price_str}"
            }
            req = urllib.request.Request(
                self.slack_webhook,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=10, context=self.ssl_context) as resp:
                return resp.status == 200
        except Exception as e:
            logger.error(f"Failed to send Slack webhook: {e}")
            return False

    def _send_line(self, site: str, title: str, price_str: str, url: str) -> bool:
        try:
            msg = f"🚨【一番くじロット検知】\n{site}\n\n{title}\n\n価格: {price_str}\nURL: {url}"
            payload = {
                "to": self.line_user_id,
                "messages": [{"type": "text", "text": msg}]
            }
            req = urllib.request.Request(
                "https://api.line.me/v2/bot/message/push",
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.line_token}"
                }
            )
            with urllib.request.urlopen(req, timeout=10, context=self.ssl_context) as resp:
                return resp.status == 200
        except Exception as e:
            logger.error(f"Failed to send LINE message: {e}")
            return False

    def _send_gmail(self, site: str, title: str, price_str: str, url: str) -> bool:
        if not self.gmail_sender or not self.gmail_app_password:
            return False
        recipient = self.gmail_recipient or self.gmail_sender
        subject = f"【一番くじロット検知】{site} - {title[:35]}"

        body_text = f"""【一番くじロット販売 検知アラート！】
「一番くじ NARUTO-ナルト- 疾風伝 サスケvsイタチ編」のロット販売が検知されました！

販売サイト: {site}
価格: {price_str}
商品名: {title}
商品ページURL: {url}

-- 
一番くじ NARUTO ロット監視システム
"""

        body_html = f"""
        <html>
        <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #e1e4e8; border-radius: 8px;">
                <h2 style="color: #d9381e; margin-top: 0;">🚨 一番くじロット販売 検知アラート！</h2>
                <p>「<strong>一番くじ NARUTO-ナルト- 疾風伝 サスケvsイタチ編</strong>」のロット販売が検知されました！</p>
                <table style="width: 100%; border-collapse: collapse; margin: 20px 0; background-color: #f8f9fa;">
                    <tr>
                        <td style="padding: 10px; border: 1px solid #dee2e6; font-weight: bold; width: 30%;">販売サイト</td>
                        <td style="padding: 10px; border: 1px solid #dee2e6;">{site}</td>
                    </tr>
                    <tr>
                        <td style="padding: 10px; border: 1px solid #dee2e6; font-weight: bold;">価格</td>
                        <td style="padding: 10px; border: 1px solid #dee2e6; color: #d9381e; font-size: 1.1em; font-weight: bold;">{price_str}</td>
                    </tr>
                    <tr>
                        <td style="padding: 10px; border: 1px solid #dee2e6; font-weight: bold;">商品名</td>
                        <td style="padding: 10px; border: 1px solid #dee2e6;">{title}</td>
                    </tr>
                </table>
                <div style="text-align: center; margin: 25px 0;">
                    <a href="{url}" style="background-color: #d9381e; color: #ffffff; padding: 12px 24px; text-decoration: none; border-radius: 5px; font-weight: bold; display: inline-block;">商品ページを開く</a>
                </div>
                <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
                <p style="font-size: 12px; color: #6a737d; text-align: center;">一番くじ ロット監視システム</p>
            </div>
        </body>
        </html>
        """

        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"一番くじロット監視 <{self.gmail_sender}>"
            msg["To"] = recipient

            msg.attach(MIMEText(body_text, "plain", "utf-8"))
            msg.attach(MIMEText(body_html, "html", "utf-8"))

            clean_pw = self.gmail_app_password.replace(" ", "").strip()
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=12, context=self.ssl_context) as server:
                server.login(self.gmail_sender, clean_pw)
                server.send_message(msg)

            logger.info(f"Sent Gmail notification to {recipient} successfully.")
            return True
        except Exception as e:
            logger.error(f"Failed to send Gmail notification: {e}")
            return False

    def send_test_notification(self) -> Dict[str, bool]:
        """Send test notifications to test channel configurations."""
        sample_item = {
            "title": "【テスト通知】一番くじ NARUTO-ナルト- 疾風伝 サスケvsイタチ編 1ロット (未開封80本＋ラストワン賞)",
            "url": "https://1kuji.com",
            "price": 64000,
            "site": "テスト通知"
        }
        results = {}
        if self.macos_desktop:
            results["macos_desktop"] = self._send_macos(sample_item["site"], sample_item["title"], f"¥{sample_item['price']:,}")
        if self.discord_webhook:
            results["discord"] = self._send_discord(sample_item["site"], sample_item["title"], f"¥{sample_item['price']:,}", sample_item["url"])
        if self.gmail_sender and self.gmail_app_password:
            results["gmail"] = self._send_gmail(sample_item["site"], sample_item["title"], f"¥{sample_item['price']:,}", sample_item["url"])
        if self.slack_webhook:
            results["slack"] = self._send_slack(sample_item["site"], sample_item["title"], f"¥{sample_item['price']:,}", sample_item["url"])
        if self.line_token and self.line_user_id:
            results["line"] = self._send_line(sample_item["site"], sample_item["title"], f"¥{sample_item['price']:,}", sample_item["url"])
        return results
