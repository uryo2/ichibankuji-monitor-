#!/usr/bin/env bash
# macOS 常駐サービス(LaunchAgent) 登録・解除スクリプト

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PLIST_NAME="com.user.ichibankujimonitor.plist"
TARGET_PLIST="$HOME/Library/LaunchAgents/$PLIST_NAME"

case "$1" in
    --uninstall|-u)
        echo "=== macOS 常駐サービスを解除します ==="
        launchctl unload "$TARGET_PLIST" 2>/dev/null
        rm -f "$TARGET_PLIST"
        echo "解除完了しました。"
        ;;
    *)
        echo "=== macOS 常駐サービスとして登録・起動します ==="
        mkdir -p "$HOME/Library/LaunchAgents"
        mkdir -p "$DIR/data"

        # 既存のジョブがあればアンロード
        launchctl unload "$TARGET_PLIST" 2>/dev/null

        # パス置換して配置
        sed "s|__MONITOR_DIR__|$DIR|g" "$DIR/com.user.ichibankujimonitor.plist" > "$TARGET_PLIST"

        # 読み込み・起動
        launchctl load -w "$TARGET_PLIST"

        echo "✅ 登録完了！Mac起動時に自動で常駐し、バックグラウンドで監視を継続します。"
        echo "ステータス確認: launchctl list | grep ichibankujimonitor"
        echo "ログ確認: tail -f \"$DIR/data/daemon.log\""
        echo "停止・削除したい場合: ./scripts/setup_mac_daemon.sh --uninstall"
        ;;
esac
