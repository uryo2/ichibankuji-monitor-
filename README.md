# 一番くじ ロット販売 監視・通知システム

「**一番くじ NARUTO-ナルト- 疾風伝 サスケvsイタチ編**」（2027年2月下旬発売予定）の1ロット（全アソート・カートン）予約・販売開始を主要通販サイトで常時監視し、開始された瞬間に即座に通知するシステムです。

---

## 🌟 主な特徴

1. **ゼロ依存・即時稼働**:
   - macOS標準のPython 3（標準ライブラリのみ）で動作するため、面倒なパッケージインストール不要ですぐに動かせます。
2. **主要通販サイトを自動巡回**:
   - 楽天市場（ホビーショップのロット予約多数）
   - Yahoo!ショッピング
   - Amazon.co.jp
   - 駿河屋（ロット・フルセット販売）
   - アニメイト通販（オンラインショップ）
   - ※メルカリは設定で除外（無効化）済みです。
3. **誤検知（誤爆）防止フィルター**:
   - 「NARUTO」「サスケ」「イタチ」の必須単語判定
   - 「ロット」「カートン」「全種」「全アソート」の必須判定
   - 「単品」「バラ売り」「下位賞のみ」等の除外ワード判定
   - 価格下限フィルター（例: 25,000円未満の単品や小物出品を自動除外）
4. **多彩な即時通知対応**:
   - **Macデスクトップ通知**: 作業中のMac画面にサウンド付きバナー表示（初期設定で有効）
   - **Discord Webhook**: スマホ（iOS/Android）やPCに商品リンク付きリッチカードを即時プッシュ通知
   - **Gmail通知**: スマホに即時メール（HTML付きリッチメール）を送信
   - **Slack Webhook / LINE Messaging API** にも対応
5. **重複通知の完全防止**:
   - SQLiteデータベース（`data/monitor.db`）に検知済みURLを記録するため、同じ商品が何度も通知されることはありません。
6. **24時間バックグラウンド自動監視**:
   - 常駐バックグラウンドモードや、Mac起動時に自動で立ち上がる LaunchAgent 設定スクリプトを同梱。

---

## 🚀 クイックスタート

### 1. 動作確認（テスト通知）

まず、Macに通知が届くかテストします。

```bash
cd ichibankuji_monitor
./scripts/run.sh --test
```

Macの画面右上に通知バナーが表示され、Glass通知音が鳴れば成功です！

---

### 2. スマホへ即時通知させたい場合（Discord通知の設定）

一番くじのロット予約は数分で完売することが多いため、**スマホに即時プッシュ通知が届くDiscord Webhookの設定が最もおすすめ**です。

1. Discordで通知を受け取りたいサーバー（自分専用のサーバー等）を開く
2. チャンネル設定（歯車マーク） → **「連携 (Integrations)」** → **「ウェブフックを作成 (Webhooks)」**
3. **「ウェブフックURLをコピー」** をクリック
4. `config.json` を開き、`discord_webhook_url` にURLを貼り付ける:

```json
"notifications": {
  "macos_desktop": true,
  "discord_webhook_url": "https://discord.com/api/webhooks/xxxx/yyyy",
  "slack_webhook_url": "",
  "line_channel_access_token": "",
  "line_user_id": ""
}
```

貼り付け後、`./scripts/run.sh --test` を実行するとDiscordにテスト通知が飛びます。

---

### 3. Gmailへ通知させたい場合

Gmail宛てに直接通知メールを送信したい場合の設定方法です。

1. [Google アカウントのアプリ パスワード](https://myaccount.google.com/apppasswords) にアクセスします。
2. アプリ名に `一番くじ監視` と入力し、「作成」をクリックします。
3. 表示された **16文字のパスワード（例: `abcd efgh ijkl mnop`）** をコピーします。
4. `config.json` の以下項目に入力します：
   * `gmail_sender`: 送信元のあなたのGmailアドレス
   * `gmail_app_password`: コピーした16文字のパスワード
   * `gmail_recipient`: 受信したいメールアドレス（空欄なら送信元宛てに送信されます）

```json
"notifications": {
  "gmail_sender": "your_email@gmail.com",
  "gmail_app_password": "xxxx xxxx xxxx xxxx",
  "gmail_recipient": "your_email@gmail.com"
}
```

---

### 4. 監視システムの起動方法

用途に合わせて3つの起動方法から選べます。

#### ① フォアグラウンドで実行（画面でログを見ながら動かす）
```bash
./scripts/run.sh
# または: python3 monitor.py
```
※停止する場合はキーボードで `Ctrl + C` を押します。

#### ② バックグラウンドで実行（ターミナルを閉じても動かす）
```bash
# 起動
./scripts/run.sh --daemon

# 稼働状況・直近ログの確認
./scripts/run.sh --status

# 停止
./scripts/run.sh --stop
```

#### ③ Mac起動時に24時間自動常駐（おすすめ）
Macの LaunchAgent に登録され、再起動してもバックグラウンドで常に監視を続けます。
```bash
# 自動常駐登録
./scripts/setup_mac_daemon.sh

# 解除したい場合
./scripts/setup_mac_daemon.sh --uninstall
```

---

## ⚙️ 設定カスタマイズ (`config.json`)

`config.json` でキーワードや巡回間隔を自由に調整できます。

```json
{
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
      "rakuten": true,
      "yahoo": true,
      "amazon": true,
      "surugaya": true,
      "mercari": true
    }
  }
}
```

* `interval_seconds`: 巡回間隔（秒）。デフォルトは300秒（5分に1回）。
* `min_price`: 1ロットの定価は約64,000円前後のため、25,000円未満の単品出品などを自動で除外します。
* `enabled_sites`: 監視したいサイトを `true` / `false` で切り替えられます。

---

## 📁 ディレクトリ構造

```
ichibankuji_monitor/
├── monitor.py                 # メイン監視実行スクリプト
├── config.json                # 設定ファイル（通知先URLやキーワード）
├── config.sample.json         # 設定ファイルのバックアップサンプル
├── requirements.txt           # オプション依存（標準構成ならインストール不要）
├── core/
│   ├── config.py              # 設定読み込み
│   ├── database.py            # SQLite重複検知・履歴管理
│   ├── filter.py              # 誤検知防止フィルター
│   └── notifier.py            # Mac/Discord/Slack/LINE 通知送信
├── scrapers/
│   ├── base.py                # 共通リクエスト・User-Agent制御
│   ├── rakuten.py             # 楽天市場スクレイパー
│   ├── yahoo.py               # Yahoo!ショッピングスクレイパー
│   ├── amazon.py              # Amazonスクレイパー
│   ├── surugaya.py            # 駿河屋スクレイパー
│   └── mercari.py             # メルカリスクレイパー
├── scripts/
│   ├── run.sh                 # 起動・停止・ステータス確認スクリプト
│   └── setup_mac_daemon.sh    # macOS常駐自動起動スクリプト
├── data/
│   ├── monitor.db             # 検知済みURL保存用SQLite
│   └── monitor.log            # 巡回ログファイル
└── test_monitor.py            # 単体テストスクリプト
```
