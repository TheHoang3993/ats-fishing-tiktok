#!/usr/bin/env python3
"""Dựng video ATS FISHING. Dùng: python3 build.py clips.json out.mp4
clips.json: {"dir": "...", "clips":[{"f":"c01.mp4","cap":"...","ss":null,"end":null}, ...]}
ss/end null = tự cắt theo năng lượng giọng nói."""
import json, subprocess, sys, os, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 720, 1280
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def voice_env(path, win=0.05):
    """Năng lượng dải giọng nói (250-3800 Hz) theo cửa sổ 0.05 s -> (dB array)."""
    sr = 16000
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(sr),
                        "-af", "highpass=f=250,lowpass=f=3800", "-f", "s16le", "-"],
                       capture_output=True, check=True)
    a = np.frombuffer(p.stdout, dtype=np.int16).astype(np.float64) / 32768
    n = int(sr * win)
    m = len(a) // n
    r = np.sqrt((a[: m * n].reshape(m, n) ** 2).mean(axis=1) + 1e-12)
    return 20 * np.log10(r), win


def auto_cut(path, gap=1.0, pre=0.10, post=0.12, min_tail=0.8, thr_off=7.0):
    db, win = voice_env(path)
    floor = np.percentile(db, 10)
    on = db > floor + thr_off
    segs, s = [], None
    for i, v in enumerate(on):
        if v and s is None:
            s = i
        if not v and s is not None:
            segs.append([s * win, i * win]); s = None
    if s is not None:
        segs.append([s * win, len(on) * win])
    segs = [x for x in segs if x[1] - x[0] >= 0.12]
    merged = []
    for x in segs:
        if merged and x[0] - merged[-1][1] < gap:
            merged[-1][1] = x[1]
        else:
            merged.append(x)
    # bỏ đoạn cuối ngắn (Ah/Oh/Ha) sau khoảng lặng
    while len(merged) > 1 and merged[-1][1] - merged[-1][0] < min_tail:
        merged.pop()
    if not merged:
        return 0.0, None
    return max(0.0, merged[0][0] - pre), merged[-1][1] + post


def caption_png(text, out):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    size = 44
    while size > 26:
        f = ImageFont.truetype(FONT, size)
        if d.textlength(text, font=f) <= 600:
            break
        size -= 2
    f = ImageFont.truetype(FONT, size)
    tw = d.textlength(text, font=f)
    x, y = (W - tw) / 2, 1010
    d.rounded_rectangle((x - 22, y - 14, x + tw + 22, y + size + 18), 18, fill=(0, 0, 0, 150))
    d.text((x, y), text, font=f, fill=(255, 255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255))
    im.save(out)


def music(out, dur):
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"sine=f=220:d={dur}", "-f", "lavfi", "-i", f"sine=f=277:d={dur}",
         "-f", "lavfi", "-i", f"sine=f=330:d={dur}", "-filter_complex",
         "[0][1][2]amix=inputs=3,tremolo=f=0.4:d=0.4,lowpass=f=900,volume=0.09,aformat=sample_rates=44100:channel_layouts=stereo",
         "-t", str(dur), out])


def main(cfg_path, out):
    cfg = json.load(open(cfg_path))
    d = cfg["dir"]
    tmp = tempfile.mkdtemp()
    parts = []
    for i, c in enumerate(cfg["clips"]):
        src = os.path.join(d, c["f"])
        ss, end = c.get("ss"), c.get("end")
        if ss is None or end is None:
            a, b = auto_cut(src)
            ss = a if ss is None else ss
            end = b if end is None else end
        cap = os.path.join(tmp, f"cap{i}.png")
        caption_png(c["cap"], cap)
        o = os.path.join(tmp, f"p{i}.mp4")
        dur = end - ss
        fc = (f"[0:v]trim=start={ss}:end={end},setpts=PTS-STARTPTS,scale={W}:{H}:force_original_aspect_ratio=increase,"
              f"crop={W}:{H},eq=contrast=1.06:saturation=1.12,setsar=1[v0];[v0][1:v]overlay=0:0[v];"
              f"[0:a]atrim=start={ss}:end={end},asetpts=PTS-STARTPTS,aresample=44100,"
              f"afade=t=in:d=0.03,afade=t=out:st={max(0, dur - 0.06):.3f}:d=0.06[a]")
        run(["ffmpeg", "-y", "-i", src, "-i", cap, "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
             "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
             "-ar", "44100", "-ac", "2", "-c:a", "aac", "-b:a", "128k", o])
        parts.append(o)
        print(f"clip {c['f']}: ss={ss:.2f} end={end:.2f} dur={dur:.2f}")
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    cat = os.path.join(tmp, "cat.mp4")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", cat])
    total = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", cat],
                                 capture_output=True, text=True).stdout)
    mus = os.path.join(tmp, "mus.wav")
    music(mus, total + 1)
    run(["ffmpeg", "-y", "-i", cat, "-i", mus, "-filter_complex",
         "[0:v]setpts=PTS/1.12[v];[0:a]atempo=1.12[va];[1:a]atempo=1.12[ma];"
         "[va][ma]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[a]",
         "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-b:v", "1500k", "-maxrate", "2000k",
         "-bufsize", "4000k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out])
    print("OUT", out, os.path.getsize(out) / 1e6, "MB")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
