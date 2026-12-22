#!/usr/bin/env bash
# 自動編集: 無音カット → 字幕(短く区切る)を焼き込み → 最初と最後にフェード
# 使い方: tools/edit.sh 入力.mp4 出力.mp4 [モデル=small] [言語=ja]
set -euo pipefail
in="${1:?使い方: $0 入力.mp4 出力.mp4 [モデル] [言語]}"; out="${2:?出力ファイル名が必要です}"
model="${3:-small}"; lang="${4:-ja}"; here="$(cd "$(dirname "$0")" && pwd)"
[ -f "$in" ] || { echo "ファイルが見つかりません: $in" >&2; exit 1; }
w="$(mktemp -d)"; trap 'rm -rf "$w"' EXIT
# 1) 無音(1秒以上)を探して、声のある区間だけを残す
dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$in")
if [ -n "${KEEP_FILE:-}" ]; then
  cp "$KEEP_FILE" "$w/keep.txt"   # 残す区間を自分で指定(1行に「開始秒 終了秒」)
else
ffmpeg -hide_banner -i "$in" -af silencedetect=noise=-40dB:d=1 -f null - 2>&1 | grep -oE "silence_(start|end): [0-9.]+" > "$w/sil.txt" || true
python3 - "$dur" "$w/sil.txt" > "$w/keep.txt" <<'PY'
import sys
dur=float(sys.argv[1]); pad=0.15; keep=[]; pos=0.0
ev=[l.split() for l in open(sys.argv[2])]
for k,v in ev:
    v=float(v)
    if k=="silence_start:":
        if v+pad>pos: keep.append((pos,v+pad))
    else: pos=max(v-pad,0)
if pos<dur: keep.append((pos,dur))
for a,b in keep: print(f"{a:.3f} {b:.3f}")
PY
fi
n=$(wc -l < "$w/keep.txt"); fc=""; cat=""; i=0
while read -r a b; do
  fc+="[0:v]trim=$a:$b,setpts=PTS-STARTPTS[v$i];[0:a]atrim=$a:$b,asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st=$(awk "BEGIN{printf \"%.3f\", $b-$a-0.02}"):d=0.02[a$i];"; cat+="[v$i][a$i]"; i=$((i+1))
done < "$w/keep.txt"
ffmpeg -y -loglevel error -i "$in" -filter_complex "${fc}${cat}concat=n=$n:v=1:a=1[v][a]" -map "[v]" -map "[a]" -c:v libx264 -pix_fmt yuv420p -c:a aac "$w/cut.mp4"
# 2) 字幕を作って短く区切る
"$here/subtitle.sh" "$w/cut.mp4" "$model" "$lang" >/dev/null
python3 "$here/split_srt.py" "$w/subtitles/cut.srt" "$w/s.srt" 20 "$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$w/cut.mp4")"
# 3) 字幕を焼き込み、フェード
d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$w/cut.mp4"); fo=$(awk "BEGIN{printf \"%.3f\", $d-0.7}")
ffmpeg -y -loglevel error -i "$w/cut.mp4" -vf "subtitles=$w/s.srt:force_style='FontName=WenQuanYi Zen Hei,FontSize=22,Outline=2,MarginV=30',fade=t=in:d=0.7,fade=t=out:st=$fo:d=0.7" -af "afade=t=in:d=0.7,afade=t=out:st=$fo:d=0.7" -c:v libx264 -pix_fmt yuv420p -c:a aac "$out"
cp "$w/s.srt" "${out%.*}.srt"
echo "できました: $out (元 ${dur}秒 → ${d}秒) / 字幕: ${out%.*}.srt"
