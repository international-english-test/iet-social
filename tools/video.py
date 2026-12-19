"""Build a 9:16 video from reveal states (video_story_s0..s5.png) timed to a voiceover.
Usage: python3 video.py <outdir> <vo.mp3> <words.json> <anchor1,anchor2,...>
Each anchor is the first word of a spoken segment; state k appears at the k-th anchor (matched in order)."""
import json, subprocess, sys, os, re
out, vo, wj, anchors = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split(",")
words = json.load(open(wj)); clean = lambda s: re.sub(r"[^\w']", "", s)
times, i = [], 0
for w in words:
    if i < len(anchors) and clean(w["text"]) == anchors[i]:
        times.append(w["start"]); i += 1
assert i == len(anchors), f"matched {i}/{len(anchors)} anchors"
dur = words[-1]["end"] + 1.6; F = 0.4
cuts = [max(t - 0.2, 0.5) for t in times]          # state k+1 starts at cuts[k]
starts = [0] + cuts; ends = cuts + [dur]
inp, flt = [], []
for k in range(len(starts)):
    ln = ends[k] - starts[k] + (F if k < len(starts) - 1 else 0)
    inp += ["-framerate", "30", "-loop", "1", "-t", f"{ln:.2f}", "-i", os.path.join(out, f"video_story_s{k}.png")]
    flt.append(f"[{k}]format=yuv420p[a{k}]")
prev = "a0"
for k in range(1, len(starts)):
    flt.append(f"[{prev}][a{k}]xfade=transition=fade:duration={F}:offset={cuts[k-1]:.2f}[x{k}]"); prev = f"x{k}"
n = len(starts)
flt.append(f"[{n}]apad=pad_dur=1.6,loudnorm=I=-14:TP=-1.5,aresample=48000,aformat=channel_layouts=stereo[au]")
tmp = os.path.join(out, "tmp_video.mp4")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inp, "-i", vo, "-filter_complex", ";".join(flt), "-map", f"[{prev}]", "-map", "[au]",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", "30", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
                "-shortest", "-movflags", "+faststart", tmp], check=True)
os.replace(tmp, os.path.join(out, "short_9x16.mp4")); print(os.path.join(out, "short_9x16.mp4"))
