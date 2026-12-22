#!/usr/bin/env bash
# 必要な無料ツールを確認し、無ければ入れる(ffmpeg / Whisper / 日本語フォント)
set -euo pipefail
command -v ffmpeg >/dev/null || { apt-get update -q >/dev/null 2>&1; apt-get install -y -q ffmpeg; }
if ! command -v whisper >/dev/null; then
  python3 -m venv /opt/whisper/venv
  /opt/whisper/venv/bin/pip install -q openai-whisper --extra-index-url https://download.pytorch.org/whl/cpu
  ln -sf /opt/whisper/venv/bin/whisper /usr/local/bin/whisper
fi
fc-list :lang=ja family | grep -q "Noto Sans CJK JP" || apt-get install -y -q fonts-noto-cjk
ffmpeg -version | head -1
whisper --help >/dev/null 2>&1 && echo "whisper OK ($(/opt/whisper/venv/bin/pip show openai-whisper 2>/dev/null | awk '/^Version/{print $2}'))"
fc-list :lang=ja family | grep -c "Noto Sans CJK JP" | sed 's/^/日本語フォント(Noto Sans CJK JP): /'
