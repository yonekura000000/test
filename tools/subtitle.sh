#!/usr/bin/env bash
# 動画/音声ファイルから、字幕(.srt)と文字起こし(.txt)を作る
# 使い方: tools/subtitle.sh 動画.mp4 [モデル=small] [言語=ja]
#   モデル: tiny(速い・粗い) / small(おすすめ) / medium(遅い・正確)
set -euo pipefail
in="${1:?使い方: $0 動画ファイル [tiny|small|medium] [言語コード]}"
model="${2:-small}"
lang="${3:-ja}"
[ -f "$in" ] || { echo "ファイルが見つかりません: $in" >&2; exit 1; }
command -v ffmpeg >/dev/null || { echo "ffmpeg が入っていません" >&2; exit 1; }
command -v whisper >/dev/null || { echo "whisper が入っていません" >&2; exit 1; }
out="$(dirname "$in")/subtitles"
mkdir -p "$out"
tmp="$(mktemp --suffix=.wav)"; trap 'rm -f "$tmp"' EXIT
# 声だけを取り出す(16kHz モノラル。Whisper が一番扱いやすい形)
ffmpeg -y -loglevel error -i "$in" -vn -ac 1 -ar 16000 "$tmp"
base="$(basename "${in%.*}")"
cp "$tmp" "$out/.work_$base.wav"
whisper "$out/.work_$base.wav" --model "$model" --language "$lang" \
  --output_format all --output_dir "$out" >/dev/null 2>&1
for e in srt txt vtt json tsv; do
  [ -f "$out/.work_$base.$e" ] && mv "$out/.work_$base.$e" "$out/$base.$e"
done
rm -f "$out/.work_$base.wav"
echo "できました: $out/$base.srt  /  $out/$base.txt"
