#!/usr/bin/env python3
"""テロップ(字幕)+モーショングラフィックスを ASS 形式で作る。
使い方: telop.py フレーズ.json プリセット名 出力.ass 動画の秒数 [幅=720 高さ=1280]
フレーズ.json: [{"t":"表示する文字(\\nで改行)","s":開始秒,"e":終了秒,"k":"色を変える言葉"}, ...]
プリセット: pop(ポップ) / box(シンプル帯) / mincho(明朝・上寄せ)"""
import json, sys

def bgr(rgb):  # "RRGGBB" -> ASS の &HBBGGRR&
    return f"&H{rgb[4:6]}{rgb[2:4]}{rgb[0:2]}&"

def ts(x):
    h, r = divmod(max(x, 0), 3600); m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02}:{s:05.2f}"

# ---- プリセット(ここを書き換えれば 色・サイズ・位置・動き が変わる) ----
PRESETS = {
  "pop": dict(font="Noto Sans CJK JP", bold=1, size=76, fill="FFFFFF", edge="FF3D8B", edge_w=9,
              shadow=4, kw="FFE600", y=0.80, box=None, anim="pop",
              accent="FF3D8B", tag="今日のごはん", tag_text="FFFFFF"),
  "box": dict(font="Noto Sans CJK JP", bold=1, size=58, fill="FFFFFF", edge="000000", edge_w=0,
              shadow=0, kw="5CE1FF", y=0.88, box=("000000", 0x70), anim="fade",
              accent="1E90FF", tag="今日のごはん", tag_text="FFFFFF"),
  "mincho": dict(font="Noto Serif CJK JP", bold=1, size=70, fill="FFFFFF", edge="1A1A1A", edge_w=6,
              shadow=2, kw="FFC857", y=0.17, box=None, anim="slide",
              accent="E8B04A", tag="今日のごはん", tag_text="1A1A1A"),
}

def build(phr, name, dur, W, H):
    p = PRESETS[name]; D = int(dur * 1000)
    out = [f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: T,{p['font']},{p['size']},{bgr(p['fill'])},&H000000&,{bgr(p['edge'])},&H80000000&,{p['bold']},0,0,0,100,100,2,0,1,{p['edge_w']},{p['shadow']},5,30,30,30,1
Style: G,{p['font']},40,&H00FFFFFF&,&H000000&,&H00000000&,&H00000000&,1,0,0,0,100,100,2,0,1,0,0,5,0,0,0,1

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text"""]
    x, y = W // 2, int(H * p["y"])
    for ph in phr:
        s, e = ph["s"], ph["e"]
        txt = ph["t"].replace("\n", "\\N")
        if ph.get("k") and ph["k"] in txt:   # キーワードだけ色を変えて少し大きく
            txt = txt.replace(ph["k"], "{\\c%s\\fscx112\\fscy112}%s{\\c%s\\fscx100\\fscy100}" % (bgr(p["kw"]), ph["k"], bgr(p["fill"])))
        if p["anim"] == "pop":    # ぽんっと拡大して弾む
            tag = f"\\pos({x},{y})\\fscx55\\fscy55\\fad(60,120)\\t(0,130,\\fscx116\\fscy116)\\t(130,240,\\fscx100\\fscy100)"
        elif p["anim"] == "slide":  # 上からスッと降りる
            tag = f"\\move({x},{y-50},{x},{y},0,200)\\fad(150,120)"
        else:                       # ふわっと表示
            tag = f"\\pos({x},{y})\\fad(140,120)"
        if p["box"]:  # 半透明の黒い帯(文字の背景)
            col, a = p["box"]; wd = int(W * 0.94)
            n = txt.count("\\N") + 1; h = int(p["size"] * (1.5 * n + 0.9))
            out.append(f"Dialogue: 0,{ts(s)},{ts(e)},G,,0,0,0,,{{\\an7\\pos({x - wd//2},{y - h//2})\\1c{bgr(col)}\\alpha&H{a:02X}&\\fad(140,120)\\p1}}m 0 0 l {wd} 0 {wd} {h} 0 {h}{{\\p0}}")
        out.append(f"Dialogue: 1,{ts(s)},{ts(e)},T,,0,0,0,,{{\\an5{tag}}}{txt}")
    # --- モーショングラフィックス ---
    # (1) 左上のタグが横からスライドイン
    tw, th = 40 + len(p["tag"]) * 42, 78
    out.append(f"Dialogue: 2,{ts(0.15)},{ts(dur)},G,,0,0,0,,{{\\an7\\move({-tw},70,0,70,0,320)\\1c{bgr(p['accent'])}\\fad(0,200)\\p1}}m 0 0 l {tw} 0 {tw} {th} 0 {th}{{\\p0}}")
    out.append(f"Dialogue: 3,{ts(0.15)},{ts(dur)},G,,0,0,0,,{{\\an4\\move({-tw+22},{70+th//2},22,{70+th//2},0,320)\\c{bgr(p['tag_text'])}\\fad(0,200)}}{p['tag']}")
    # (2) 下の進行バー(動画の進みに合わせて右へ伸びる)
    out.append(f"Dialogue: 2,{ts(0)},{ts(dur)},G,,0,0,0,,{{\\an7\\pos(0,{H-14})\\1c{bgr(p['accent'])}\\fscx0\\t(0,{D},\\fscx100)\\p1}}m 0 0 l {W} 0 {W} 14 0 14{{\\p0}}")
    return "\n".join(out) + "\n"

if __name__ == "__main__":
    ph = json.load(open(sys.argv[1], encoding="utf-8"))
    W = int(sys.argv[5]) if len(sys.argv) > 5 else 720
    H = int(sys.argv[6]) if len(sys.argv) > 6 else 1280
    open(sys.argv[3], "w", encoding="utf-8").write(build(ph, sys.argv[2], float(sys.argv[4]), W, H))
