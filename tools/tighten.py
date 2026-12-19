"""Shorten pauses and speed up a voiceover, keeping word timings in step.
Usage: python3 tighten.py <vo.mp3> <words.json> <out.mp3> <out_words.json> [speed=1.1] [max_gap=0.28]"""
import json, subprocess, sys
vo, wj, ovo, owj = sys.argv[1:5]
speed = float(sys.argv[5]) if len(sys.argv) > 5 else 1.1
G = float(sys.argv[6]) if len(sys.argv) > 6 else 0.28
words = [w for w in json.load(open(wj)) if w.get("type", "word") == "word"]
# keep [a,b) segments of the original; silences longer than G are cut to G (half kept on each side)
import re
log = subprocess.run(["ffmpeg", "-i", vo, "-af", "silencedetect=noise=-38dB:d=0.2", "-f", "null", "-"], capture_output=True, text=True).stderr
st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]; en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
segs, a = [], 0.0
for s0, e0 in zip(st, en):
    if s0 > 0.05 and e0 - s0 > G:
        segs.append((a, s0 + G / 2)); a = e0 - G / 2
segs.append((a, words[-1]["end"] + 0.15))
def remap(t):
    off = 0.0
    for s, e in segs:
        if t < s: return off / speed
        if t <= e: return (off + t - s) / speed
        off += e - s
    return off / speed
flt = "".join(f"[0]atrim={s:.3f}:{e:.3f},asetpts=PTS-STARTPTS[s{i}];" for i, (s, e) in enumerate(segs))
flt += "".join(f"[s{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=0:a=1,atempo={speed}[o]"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vo, "-filter_complex", flt, "-map", "[o]", "-b:a", "192k", ovo], check=True)
json.dump([{**w, "start": round(remap(w["start"]), 3), "end": round(remap(w["end"]), 3)} for w in words], open(owj, "w"))
print(ovo, round(remap(words[-1]["end"] + 0.15), 2), "s")
