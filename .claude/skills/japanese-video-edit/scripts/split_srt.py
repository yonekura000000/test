#!/usr/bin/env python3
"""長い字幕を「。」「、」で区切って、1行あたり最大N文字の短い字幕に分ける。
時間は文字数に比例して配分する。使い方: split_srt.py 入力.srt 出力.srt [最大文字数=20]"""
import re, sys

def t2s(t):
    h, m, s = t.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)

def s2t(x):
    x = max(x, 0)
    h, r = divmod(x, 3600); m, s = divmod(r, 60)
    return f"{int(h):02}:{int(m):02}:{s:06.3f}".replace(".", ",")

def pieces(text, n):
    out = []
    for sent in re.findall(r"[^。！？!?]+[。！？!?]?", text):
        parts = re.findall(r"[^、,]+[、,]?", sent)
        cur = ""
        for p in parts:
            if cur and len(cur) + len(p) > n:
                out.append(cur); cur = p
            else:
                cur += p
        if cur: out.append(cur)
    return [p.strip() for p in out if p.strip()]

src, dst = sys.argv[1], sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 20
maxt = float(sys.argv[4]) if len(sys.argv) > 4 else 1e9  # 動画の長さを超えないように
blocks = re.split(r"\n\s*\n", open(src, encoding="utf-8").read().strip())
res, idx = [], 1
for b in blocks:
    lines = b.strip().split("\n")
    a, z = [t2s(x.strip()) for x in lines[1].split("-->")]
    z = min(z, maxt)
    if a >= z: continue
    ps = pieces(" ".join(lines[2:]), n)
    total = sum(len(p) for p in ps) or 1
    t = a
    for p in ps:
        d = (z - a) * len(p) / total
        res.append(f"{idx}\n{s2t(t)} --> {s2t(t + d)}\n{p}\n"); idx += 1; t += d
open(dst, "w", encoding="utf-8").write("\n".join(res))
