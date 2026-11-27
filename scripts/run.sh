#!/usr/bin/env bash
# 一番くじ ロット監視システム 実行管理スクリプト

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PID_FILE="$DIR/data/monitor.pid"
LOG_FILE="$DIR/data/monitor.log"

cd "$DIR"

mkdir -p "$DIR/data"

case "$1" in
    --test)
        echo "=== テスト通知を送信します ==="
        python3 "$DIR/monitor.py" --test-notify
        ;;
    --once)
        echo "=== 1回のみ巡回を実行します ==="
        python3 "$DIR/monitor.py" --once
        ;;
    --daemon|-d)
        if [ -f "$PID_FILE" ] && kill -0 $(cat "$PID_FILE") 2>/dev/null; then
            echo "既にバックグラウンドで稼働中です (PID: $(cat "$PID_FILE"))"
            exit 1
        fi
        echo "=== バックグラウンドで起動します ==="
        nohup python3 "$DIR/monitor.py" > "$LOG_FILE" 2>&1 &
        echo $! > "$PID_FILE"
        echo "起動完了 (PID: $!). ログ: tail -f \"$LOG_FILE\""
        ;;
    --stop)
        if [ -f "$PID_FILE" ]; then
            PID=$(cat "$PID_FILE")
            if kill -0 "$PID" 2>/dev/null; then
                echo "プロセス $PID を停止しています..."
                kill -TERM "$PID"
                rm -f "$PID_FILE"
                echo "停止しました。"
            else
                echo "プロセス $PID は動作していません。PIDファイルを削除します。"
                rm -f "$PID_FILE"
            fi
        else
            echo "PIDファイルが見つかりません。稼働していません。"
        fi
        ;;
    --status)
        if [ -f "$PID_FILE" ] && kill -0 $(cat "$PID_FILE") 2>/dev/null; then
            echo "稼働中 (PID: $(cat "$PID_FILE"))"
            echo "--- 最新ログ (末尾10行) ---"
            tail -n 10 "$LOG_FILE"
        else
            echo "停止中"
        fi
        ;;
    *)
        echo "=== 一番くじロット監視システムをフォアグラウンドで起動します ==="
        echo "（停止するには Ctrl + C を押してください）"
        python3 "$DIR/monitor.py"
        ;;
esac
