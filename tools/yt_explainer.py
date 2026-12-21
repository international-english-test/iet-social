"""IET YouTube long-form explainer video (16:9) from youtube/<dir>/episode.json ("format": "explainer").

Usage:
  python3 yt_explainer.py script <episode_dir>
      -> script_part1.txt / script_part2.txt (split after the "cta" slide; one ElevenLabs generation each)
  python3 yt_explainer.py build <episode_dir> <vo1.mp3> <words1.json> <vo2.mp3> <words2.json>
      -> long_16x9.mp4, thumbnail.png (1280x720), chapters.txt, description.txt
Slide types: title, ladder (optional "groups"), level, points, cta, outro. Each slide has "vo" (narration);
"chapter" starts a YouTube chapter. Slides are timed by finding the first words of each "vo" in the transcript.
No scores or level estimates in this format: viewers learn about levels; the test link is in the description.
"""
import asyncio, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from yt_long import CSS as BASE_CSS, FONTS, LOGO, QR, NAVY, RED, MUTED, GREEN, e, clean, shoot, clip, run, HERE

UTM = "https://internationalenglishtest.com/?utm_source=youtube&utm_medium=video&utm_campaign={camp}&utm_content={code}"
LEVELS = [("A1", "Beginner"), ("A2", "Elementary"), ("B1", "Intermediate"), ("B2", "Upper int."), ("C1", "Advanced"), ("C2", "Proficiency")]
GROUPS = [("Basic user", "#64748B"), ("Independent user", NAVY), ("Proficient user", RED)]

CSS = BASE_CSS + f"""
.ladder{{display:grid;grid-template-columns:repeat(6,1fr);gap:22px;margin-top:60px;align-items:end}}
.rung{{background:#fff;border-radius:24px;padding:28px 16px;text-align:center;box-shadow:0 10px 30px -14px rgba(11,31,58,.2)}}
.rung .l{{font-size:76px;font-weight:700;letter-spacing:-.03em}}.rung .n{{font-size:26px;color:{MUTED};margin-top:6px}}
.grp{{display:grid;grid-template-columns:repeat(3,1fr);gap:22px;margin-top:22px}}.grp div{{border-radius:16px;padding:18px;text-align:center;color:#fff;font-weight:600;font-size:32px}}
.lvwrap{{display:flex;gap:70px;margin-top:56px;align-items:flex-start}}
.badge2{{flex:none;width:380px;height:380px;border-radius:40px;background:{NAVY};color:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center}}
.badge2 .l{{font-size:190px;font-weight:700;letter-spacing:-.05em;line-height:1}}.badge2 .n{{font-family:'EB Garamond',serif;font-style:italic;font-size:46px;color:#F4A8A8;margin-top:10px}}
.can .k{{font-family:'Geist Mono',monospace;font-size:26px;letter-spacing:.14em;color:{RED}}}
.can ul{{list-style:none;padding:0;margin-top:22px}}.can li{{font-size:46px;line-height:1.25;margin-top:22px;display:flex;gap:22px}}.can li:before{{content:"✓";color:{GREEN};font-weight:700}}
.ex{{margin-top:44px;background:#fff;border-left:10px solid {RED};border-radius:18px;padding:30px 40px;font-family:'EB Garamond',serif;font-size:50px;line-height:1.3;box-shadow:0 10px 30px -14px rgba(11,31,58,.2)}}
.ex small{{display:block;font-family:'Geist Mono',monospace;font-size:22px;letter-spacing:.14em;color:{MUTED};margin-bottom:10px}}
.btn{{align-self:flex-start}}.badge2 .n.sm{{font-size:36px}}
.fix{{margin-top:50px;display:grid;gap:26px}}.fx{{border-radius:22px;padding:34px 44px;font-size:54px;line-height:1.25;display:flex;gap:28px;align-items:baseline;background:#fff;box-shadow:0 10px 30px -14px rgba(11,31,58,.2)}}
.fx b{{font-size:48px}}.fx.bad{{color:#94A3B8;text-decoration:line-through;text-decoration-thickness:3px}}.fx.bad b{{color:{RED};text-decoration:none}}.fx.good{{border:3px solid {GREEN};background:#F0FDF4}}.fx.good b{{color:{GREEN}}}
.why{{margin-top:30px;font-size:40px;line-height:1.35;color:{MUTED}}}
.pts{{list-style:none;padding:0;margin-top:40px}}.pts li{{font-size:48px;margin-top:26px;display:flex;gap:22px}}.pts li:before{{content:"→";color:{RED}}}
"""

def frame(inner, tag, foot=True, cls="f"):
    ft = ('<div class="foot"><span class="l">CEFR level test + verifiable certificate → link in description</span>'
          '<span>internationalenglishtest.com</span></div>') if foot else ""
    return (f'<!doctype html><html lang="en-GB"><head><meta charset="utf-8">{FONTS}<style>{CSS}</style></head><body>'
            f'<div class="{cls}"><div class="bar"><i></i><i></i></div><div class="top"><img src="{LOGO}"><div class="tag">{e(tag)}</div></div>{inner}{ft}</div></body></html>')

def rich(t):
    import re
    return ''.join(f'<em class="it">{e(x[1:-1])}</em>' if x.startswith('*') else e(x) for x in re.split(r'(\*[^*]+\*)', t))

TRUST = '<p class="trust">ALTE Associate Member · 135,000+ certificates · 210+ countries</p>'
CERT = ('<div class="cardc" style="padding:40px 50px;width:680px"><div class="t">Certificate of English Proficiency</div>'
        '<div class="s">CEFR · VERIFIABLE BY QR</div><div class="lvl">A1–C2</div>'
        f'<div class="qr">{QR}<span>Verify online with the certificate code</span></div></div>')

def slide_html(s, tag):
    t = s["type"]
    if t == "title":
        rungs = ''.join(f'<div class="rung" style="padding-top:{28 + i * 22}px"><div class="l">{l}</div><div class="n">{e(n)}</div></div>' for i, (l, n) in enumerate(LEVELS))
        return frame(f'<h1>{rich(s["h"])}</h1><p class="sub">{e(s.get("sub", ""))}</p><div class="ladder" style="margin-top:70px">{rungs}</div>', tag)
    if t == "ladder":
        rungs = ''.join(f'<div class="rung" style="padding-top:{28 + i * 22}px"><div class="l">{l}</div><div class="n">{e(n)}</div></div>' for i, (l, n) in enumerate(LEVELS))
        grp = ('<div class="grp">' + ''.join(f'<div style="background:{c}">{g}</div>' for g, c in GROUPS) + '</div>') if s.get("groups") else ""
        return frame(f'<h1 style="font-size:100px;margin-top:50px">{rich(s["h"])}</h1><p class="sub" style="margin-top:20px">{e(s.get("sub", ""))}</p><div class="ladder">{rungs}</div>{grp}', tag)
    if t == "level":
        lis = ''.join(f'<li>{e(c)}</li>' for c in s["can"])
        return frame(f'<div class="lvwrap"><div class="badge2"><div class="l">{e(s["lvl"])}</div><div class="n{" sm" if len(s["name"])>12 else ""}">{e(s["name"])}</div></div>'
                     f'<div class="can"><div class="k">AT {e(s["lvl"])}, YOU CAN</div><ul>{lis}</ul></div></div>'
                     f'<div class="ex"><small>EXAMPLE · {e(s["lvl"])}</small>“{e(s["ex"])}”</div>', tag)
    if t == "points":
        lis = ''.join(f'<li>{e(p)}</li>' for p in s["points"])
        return frame(f'<h1 style="font-size:100px">{rich(s["h"])}</h1><ul class="pts">{lis}</ul>', tag)
    if t == "fix":  # common mistake: wrong -> right + why
        return frame(f'<div class="lv" style="margin-top:50px;color:{RED};font-family:Geist Mono,monospace;font-size:28px;letter-spacing:.14em">{e(s.get("label", "COMMON MISTAKE"))}</div>'
                     f'<div class="fix"><div class="fx bad"><b>✗</b><span>{e(s["wrong"])}</span></div><div class="fx good"><b>✓</b><span>{e(s["right"])}</span></div></div>'
                     f'<p class="why">{e(s["why"])}</p>', tag)
    if t == "quiz":  # score-free question; "reveal": true shows the answer
        ok = s["answer"]; rev = s.get("reveal")
        opts = ''.join(f'<div class="opt{(" ok" if i == ok else " no") if rev else ""}"><b>{"ABCD"[i]}</b><span>{e(o)}</span></div>' for i, o in enumerate(s["options"]))
        stem = e(s["q"]).replace("___", f'<span style="color:#86EFAC">{e(s["options"][ok])}</span>' if rev else "<u>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;</u>")
        exp = f'<div class="exp"><b>{"ABCD"[ok]}</b> · {e(s["explain"])}</div>' if rev else ""
        return frame(f'<div class="qbox"><div class="lv">QUESTION {s["n"]} · {e(s.get("level", ""))}</div><div class="q">{stem}</div></div><div class="opts">{opts}</div>{exp}', tag)
    if t == "cta":
        return frame('<h1 style="font-size:104px">Need a <em class="it">certificate?</em></h1>'
                     '<p class="sub">Grammar, vocabulary, reading and listening. Online, in about 30 minutes.</p>'
                     '<div class="btn">Link in the description →</div>' + TRUST, tag, foot=False)
    if t == "outro":
        return frame('<h1 style="font-size:104px;margin-top:50px">Show your level with a <em class="it">certificate</em></h1>'
                     f'<div class="cert" style="margin-top:50px">{CERT}<div><p class="sub" style="margin-top:0">Take the test online in about 30 minutes. Anyone can verify your certificate by QR code.</p>'
                     '<div class="btn">Link in the description →</div>' + TRUST + '</div></div>', tag, foot=False)
    raise ValueError(t)

def parts(ep):
    sl = ep["slides"]; cut = next((i + 1 for i, s in enumerate(sl) if s["type"] == "cta"), (len(sl) + 1) // 2)
    return [list(range(0, cut)), list(range(cut, len(sl)))]

def write_scripts(d):
    ep = json.load(open(os.path.join(d, "episode.json")))
    for i, idx in enumerate(parts(ep), 1):
        txt = "\n\n".join(ep["slides"][j]["vo"] for j in idx)
        open(os.path.join(d, f"script_part{i}.txt"), "w").write(txt)
        print(f"part{i}: {len(txt)} chars")

def align(slides, words):
    ws = [w for w in words if w.get("type", "word") == "word"]; toks = [clean(w["text"]) for w in ws]
    starts, pos = [], 0
    for n, s in enumerate(slides):
        if n == 0:
            starts.append(0.0); continue
        m = [clean(x) for x in s["vo"].split()[:4]]
        p = pos
        while p <= len(toks) - len(m) and toks[p:p + len(m)] != m:
            p += 1
        if p > len(toks) - len(m):  # tolerate one transcription slip: match first 2 words
            m, p = m[:2], pos
            while p <= len(toks) - 2 and toks[p:p + 2] != m:
                p += 1
            assert p <= len(toks) - 2, f"slide {n} start not found: {s['vo'][:40]}"
        starts.append(max(ws[p]["start"] - 0.15, 0.0)); pos = p + len(m)
    ends = starts[1:] + [ws[-1]["end"] + 0.6]
    return list(zip(starts, ends))

def description(ep, chapters):
    url = UTM.format(camp=ep.get("campaign", "explainer"), code=f'yt_{ep["code"]}')
    lines = [ep.get("desc_intro", "All six CEFR levels explained, from A1 to C2, with what you can do at each level and a real example sentence."), "",
             "Need a verifiable CEFR certificate? Take the International English Test online, in about 30 minutes:", url, "",
             "International English Test is an ALTE Associate Member.", "", "Chapters", chapters, "", "#CEFR #EnglishLevels #EnglishTest"]
    return "\n".join(lines)

def build(d, vo1, w1, vo2, w2):
    ep = json.load(open(os.path.join(d, "episode.json"))); tag = ep.get("tag", "ENGLISH LEVELS")
    fr = os.path.join(d, "frames"); seg = os.path.join(d, "segs"); os.makedirs(fr, exist_ok=True); os.makedirs(seg, exist_ok=True)
    jobs = {f"s{i:02d}": slide_html(s, tag) for i, s in enumerate(ep["slides"])}
    th = ep["thumb"]
    thumb = frame(f'<h1>{e(th["line1"])}<br><em class="it">{e(th["accent"])}</em></h1><div class="badge">{e(th["badge"])}</div>', tag, foot=False, cls="f th")
    asyncio.run(shoot(jobs, fr, (1920, 1080))); asyncio.run(shoot({"thumbnail": thumb}, d, (1280, 720)))
    files, t, chapters = [], 0.0, []
    for idx, (vo, w) in zip(parts(ep), [(vo1, w1), (vo2, w2)]):
        slides = [ep["slides"][j] for j in idx]
        for j, s, (a, b) in zip(idx, slides, align(slides, json.load(open(w)))):
            if s.get("chapter"):
                chapters.append((t, s["chapter"]))
            out = os.path.join(seg, f"{len(files):03d}_s{j:02d}.mp4"); dur = b - a + 0.35
            clip(os.path.join(fr, f"s{j:02d}.png"), dur, out, vo, a, b - a); files.append(out); t += dur
    lst = os.path.join(seg, "list.txt"); open(lst, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in files))
    joined = os.path.join(d, "joined.tmp.mp4")
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])
    music = os.path.join(HERE, "assets/music_bed.mp3"); final = os.path.join(d, "long_16x9.tmp.mp4")
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", joined, "-stream_loop", "-1", "-i", music, "-filter_complex",
         f"[0:a]loudnorm=I=-15:TP=-2,aresample=48000[v];[1:a]atrim=0:{t:.2f},asetpts=PTS-STARTPTS,volume=-28dB,afade=t=out:st={t-3:.2f}:d=3,aresample=48000[m];"
         "[v][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.9[a]",
         "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", final])
    os.replace(final, os.path.join(d, "long_16x9.mp4")); os.remove(joined)
    ch = "\n".join(f"{int(s)//60}:{int(s)%60:02d} {l}" for s, l in chapters)
    open(os.path.join(d, "chapters.txt"), "w").write(ch)
    open(os.path.join(d, "description.txt"), "w").write(description(ep, ch))
    print(f"{os.path.join(d, 'long_16x9.mp4')}  {t/60:.1f} min\n{ch}")

if __name__ == "__main__":
    if sys.argv[1] == "script":
        write_scripts(sys.argv[2])
    elif sys.argv[1] == "stills":  # preview only
        d = os.path.abspath(sys.argv[2]); ep = json.load(open(os.path.join(d, "episode.json")))
        os.makedirs("/tmp/ytx", exist_ok=True)
        asyncio.run(shoot({f"s{i:02d}": slide_html(s, ep.get("tag", "")) for i, s in enumerate(ep["slides"])}, "/tmp/ytx", (1920, 1080)))
    else:
        build(*[os.path.abspath(a) for a in sys.argv[2:7]])
