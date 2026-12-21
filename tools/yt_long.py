"""IET YouTube long-form quiz video (16:9) from youtube/<dir>/episode.json.

Usage:
  python3 yt_long.py script <episode_dir>
      -> writes script_part1.txt and script_part2.txt (send each to ElevenLabs as one speech generation)
  python3 yt_long.py build <episode_dir> <vo1.mp3> <words1.json> <vo2.mp3> <words2.json>
      -> renders stills, cuts the voice by segment, adds 5-second countdowns, assembles long_16x9.mp4,
         thumbnail.png (1280x720), chapters + description.txt
words*.json: [{"text","start","end"}...] from ElevenLabs transcription (same format as the social pipeline).
Design follows render.py (navy #0B1F3A, red #B91C1C, grey #ECEFF3, Geist / Geist Mono / EB Garamond).
"""
import asyncio, html, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
NAVY, RED, BG, MUTED, LINE, GREEN = "#0B1F3A", "#B91C1C", "#ECEFF3", "#475569", "#E2E8F0", "#15803D"
FONTS = ''.join(f'<link rel="stylesheet" href="file://{HERE}/node_modules/@fontsource/{f}">' for f in [
    'geist/400.css', 'geist/500.css', 'geist/600.css', 'geist/700.css', 'geist-mono/600.css',
    'eb-garamond/500.css', 'eb-garamond/600-italic.css'])
LOGO = f"file://{HERE}/assets/logo-navy.webp"
NUM = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
       "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty"]
COUNTDOWN, ANSWER_PAD = 5, 0.6
e = html.escape
SITE = "https://internationalenglishtest.com/english-level-test/"

# ---------- narration ----------
def spoken_q(k, q):
    stem = re.sub(r"\s*___\s*", ", blank, ", q["q"]).strip(" ,")
    stem = re.sub(r",\s*,", ",", stem)
    stem = stem[0].upper() + stem[1:] if stem.startswith("blank") else stem
    opts = " ".join(f'{"ABCD"[i]}, {o}.' for i, o in enumerate(q["options"]))
    return f'Question {NUM[k]}. Level {q["level"]}. {stem} {opts}'

def spoken_a(q):
    return f'The answer is {"ABCD"[q["answer"]]}, {q["options"][q["answer"]]}. {q["explain"]}'

def segments(ep):
    """Ordered list of (kind, index) for the whole video, split into two narration parts."""
    n = len(ep["questions"]); half = (n + 1) // 2
    p1, p2 = [("intro", 0)], []
    for k in range(1, n + 1):
        target = p1 if k <= half else p2
        target += [("q", k), ("a", k)]
        if k == ep.get("cta_after"):
            target.append(("cta", 0))
    p2.append(("outro", 0))
    return p1, p2

def text_for(ep, kind, k):
    return {"intro": lambda: ep["intro_vo"], "cta": lambda: ep["cta_vo"], "outro": lambda: ep["outro_vo"],
            "q": lambda: spoken_q(k, ep["questions"][k - 1]), "a": lambda: spoken_a(ep["questions"][k - 1])}[kind]()

def write_scripts(d):
    ep = json.load(open(os.path.join(d, "episode.json")))
    for i, part in enumerate(segments(ep), 1):
        txt = "\n\n".join(text_for(ep, kind, k) for kind, k in part)
        open(os.path.join(d, f"script_part{i}.txt"), "w").write(txt)
        print(f"part{i}: {len(txt)} chars")

# ---------- alignment ----------
clean = lambda s: re.sub(r"[^\w']", "", s).lower().replace("’", "'")

def marker(kind, k):
    return {"intro": None, "q": ["question", NUM[k]], "a": ["the", "answer", "is"],
            "cta": ["quick", "note"], "outro": ["that's", "all"]}[kind]

def align(part, words):
    toks = [clean(w["text"]) for w in words if w.get("type", "word") == "word"]
    ws = [w for w in words if w.get("type", "word") == "word"]
    starts, pos = [], 0
    for kind, k in part:
        m = marker(kind, k)
        if m is None:
            starts.append(0.0); continue
        while pos <= len(toks) - len(m) and toks[pos:pos + len(m)] != m:
            pos += 1
        assert pos <= len(toks) - len(m), f"marker {m} for {kind}{k} not found"
        starts.append(max(ws[pos]["start"] - 0.12, 0.0)); pos += len(m)
    ends = starts[1:] + [ws[-1]["end"] + 0.5]
    return list(zip(starts, ends))

# ---------- stills ----------
CSS = f"""*{{box-sizing:border-box;margin:0}}body{{margin:0}}
.f{{width:1920px;height:1080px;position:relative;overflow:hidden;background:{BG};font-family:Geist,sans-serif;color:{NAVY};padding:90px 120px 70px;display:flex;flex-direction:column}}
.bar{{position:absolute;top:0;left:0;right:0;height:16px;display:flex}}.bar i:first-child{{flex:7;background:{NAVY}}}.bar i:last-child{{flex:3;background:{RED}}}
.top{{display:flex;justify-content:space-between;align-items:center}}.top img{{height:62px}}
.tag{{font-family:'Geist Mono',monospace;font-weight:600;font-size:24px;letter-spacing:.14em;background:#fff;border:1px solid #D5DCE6;border-radius:9999px;padding:14px 28px}}
h1{{font-weight:700;font-size:120px;line-height:1;letter-spacing:-.045em;margin-top:70px}}h1 .it{{font-family:'EB Garamond',serif;font-style:italic;font-weight:600;font-size:1.12em;color:{RED};letter-spacing:-.02em}}
.sub{{margin-top:34px;font-size:40px;line-height:1.4;color:{MUTED};max-width:1500px}}
.qbox{{margin-top:50px;background:{NAVY};color:#fff;border-radius:28px;padding:56px 64px}}.lv{{font-family:'Geist Mono',monospace;font-size:26px;letter-spacing:.14em;color:#F4A8A8}}
.q{{margin-top:20px;font-size:68px;font-weight:600;line-height:1.2;letter-spacing:-.02em}}
.opts{{margin-top:34px;display:grid;grid-template-columns:1fr 1fr;gap:24px}}
.opt{{background:#fff;border:3px solid transparent;border-radius:20px;padding:30px 36px;font-size:46px;display:flex;gap:22px;align-items:center;box-shadow:0 10px 30px -14px rgba(11,31,58,.2)}}
.opt b{{font-family:'Geist Mono',monospace;color:{RED};font-size:30px}}.opt.ok{{border-color:{GREEN};background:#F0FDF4}}.opt.ok b{{color:{GREEN}}}.opt.no{{opacity:.38}}
.exp{{margin-top:28px;font-size:38px;line-height:1.35;color:{NAVY}}}.exp b{{color:{GREEN}}}
.ring{{position:absolute;right:120px;bottom:180px;width:170px;height:170px;border-radius:9999px;background:#fff;border:10px solid {RED};display:flex;align-items:center;justify-content:center;font-weight:700;font-size:90px;color:{RED};box-shadow:0 18px 40px -12px rgba(11,31,58,.25)}}
.foot{{margin-top:auto;padding-top:24px;border-top:2px solid {NAVY};display:flex;justify-content:space-between;font-size:30px}}.foot .l{{font-weight:700;color:{RED}}}
.cert{{margin-top:50px;display:flex;gap:60px;align-items:center}}.cardc{{background:#fff;border-radius:28px;padding:50px 60px;box-shadow:0 18px 40px -12px rgba(11,31,58,.2);width:760px}}
.cardc .t{{font-family:'EB Garamond',serif;font-size:42px;font-weight:500}}.cardc .s{{font-family:'Geist Mono',monospace;font-size:22px;letter-spacing:.12em;color:{MUTED};margin-top:16px}}
.cardc .lvl{{font-size:84px;font-weight:700;margin-top:20px;letter-spacing:-.04em}}.cardc .qr{{margin-top:20px;display:flex;gap:18px;align-items:center;font-size:26px;color:{MUTED}}}
.bands{{display:grid;grid-template-columns:repeat(5,1fr);gap:20px;margin-top:50px}}.band{{background:#fff;border-radius:22px;padding:24px 20px;text-align:center;box-shadow:0 10px 30px -14px rgba(11,31,58,.2)}}
.band .p{{font-family:'Geist Mono',monospace;font-size:30px;color:{MUTED}}}.band .l{{font-size:66px;font-weight:700;margin-top:10px}}
.btn{{display:inline-block;margin-top:40px;background:{RED};color:#fff;border-radius:9999px;padding:30px 60px;font-weight:600;font-size:40px}}
.trust{{margin-top:26px;font-size:30px;color:{MUTED}}}
.th{{width:1280px;height:720px;padding:56px 70px}}.th h1{{font-size:140px;margin-top:46px}}.th .badge{{margin-top:40px;align-self:flex-start;background:{NAVY};color:#fff;border-radius:16px;padding:20px 30px;font-family:'Geist Mono',monospace;font-size:34px;letter-spacing:.06em}}
"""
QR = f'<svg width="64" height="64" viewBox="0 0 24 24" fill="none" stroke="{NAVY}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect width="5" height="5" x="3" y="3" rx="1"/><rect width="5" height="5" x="16" y="3" rx="1"/><rect width="5" height="5" x="3" y="16" rx="1"/><path d="M21 16h-3a2 2 0 0 0-2 2v3M21 21v.01M12 7v3a2 2 0 0 1-2 2H7M3 12h.01M12 3h.01M12 16v.01M16 12h1M21 12v.01M12 21v-1"/></svg>'

def frame(inner, tag="ENGLISH LEVEL QUIZ", foot=True, cls="f"):
    ft = f'<div class="foot"><span class="l">Full CEFR test + verifiable certificate → link in description</span><span>internationalenglishtest.com</span></div>' if foot else ""
    return (f'<!doctype html><html lang="en-GB"><head><meta charset="utf-8">{FONTS}<style>{CSS}</style></head><body>'
            f'<div class="{cls}"><div class="bar"><i></i><i></i></div><div class="top"><img src="{LOGO}"><div class="tag">{e(tag)}</div></div>{inner}{ft}</div></body></html>')

def qhtml(k, q, state, count=None):
    opts = ""
    for i, o in enumerate(q["options"]):
        c = "" if state != "answer" else (" ok" if i == q["answer"] else " no")
        opts += f'<div class="opt{c}"><b>{"ABCD"[i]}</b><span>{e(o)}</span></div>'
    stem = e(q["q"]).replace("___", "<u>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;</u>")
    if state == "answer":
        stem = e(q["q"]).replace("___", f'<span style="color:#86EFAC">{e(q["options"][q["answer"]])}</span>')
    ring = f'<div class="ring">{count}</div>' if count else ""
    exp = f'<div class="exp"><b>{"ABCD"[q["answer"]]}</b> · {e(q["explain"])}</div>' if state == "answer" else ""
    return frame(f'<div class="qbox"><div class="lv">QUESTION {k} / 20 · {e(q["level"])}</div><div class="q">{stem}</div></div>'
                 f'<div class="opts">{opts}</div>{exp}{ring}')

def title_html(t):
    return ''.join(f'<em class="it">{e(x[1:-1])}</em>' if x.startswith('*') else e(x) for x in re.split(r'(\*[^*]+\*)', t))

def stills(ep):
    n = len(ep["questions"]); th = ep["thumb"]
    jobs = {"intro": frame(f'<h1>{e(th["line1"])} <em class="it">{e(th["accent"])}</em></h1>'
                           f'<p class="sub">{n} questions from A1 to C2. Five seconds each. Keep count of your points.</p>'),
            "cta": frame('<h1>Quiz = grammar + <em class="it">vocabulary</em></h1>'
                         '<p class="sub">For a full CEFR-aligned test with reading and listening, and a verifiable certificate:</p>'
                         '<div class="btn">Take the English Level Test · about 30 min →</div>'
                         '<p class="trust">ALTE Associate Member · 135,000+ certificates · 210+ countries</p>', foot=False),
            "outro": frame('<h1 style="font-size:96px;margin-top:40px">Your score, a <em class="it">rough guide</em></h1><div class="bands" style="margin-top:34px">' +
                           ''.join(f'<div class="band"><div class="p">{e(p)}</div><div class="l">{e(l)}</div></div>' for p, l in ep["bands"]) +
                           '</div><div class="cert" style="margin-top:34px"><div class="cardc" style="padding:32px 44px;width:640px"><div class="t">Certificate of English Proficiency</div>'
                           '<div class="s">CEFR · VERIFIABLE BY QR</div><div class="lvl">A1–C2</div>'
                           f'<div class="qr">{QR}<span>Verify online with the certificate code</span></div></div>'
                           '<div><p class="sub" style="margin-top:0">Measure all skills with the full test and get a verifiable CEFR certificate.</p>'
                           '<div class="btn">Link in the description →</div>'
                           '<p class="trust">ALTE Associate Member · 135,000+ certificates · 210+ countries</p></div></div>', foot=False)}
    for k, q in enumerate(ep["questions"], 1):
        jobs[f"q{k}"] = qhtml(k, q, "ask")
        for c in range(COUNTDOWN, 0, -1):
            jobs[f"q{k}_c{c}"] = qhtml(k, q, "ask", c)
        jobs[f"a{k}"] = qhtml(k, q, "answer")
    thumb = frame(f'<h1>{e(th["line1"])}<br><em class="it">{e(th["accent"])}</em></h1><div class="badge">{e(th["badge"])}</div>', foot=False, cls="f th")
    return jobs, thumb

async def shoot(jobs, outdir, size):
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        br = await pw.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"))
        pg = await br.new_page(viewport={"width": size[0], "height": size[1]})
        for name, doc in jobs.items():
            p = os.path.join(outdir, f"_{name}.html"); open(p, "w").write(doc)
            await pg.goto("file://" + p); await pg.evaluate("document.fonts.ready"); await pg.wait_for_timeout(60)
            await pg.screenshot(path=os.path.join(outdir, f"{name}.png"), type="png"); os.remove(p)
        await br.close()

# ---------- assembly ----------
def run(cmd):
    subprocess.run(cmd, check=True)

def clip(img, dur, out, audio=None, a0=0.0, alen=None):
    alen = dur if alen is None else alen  # audio taken from the voice; the rest of dur is silence
    tmp = out[:-4] + ".tmp.mp4"
    a = ["-i", audio, "-af", f"atrim={a0:.3f}:{a0+alen:.3f},asetpts=PTS-STARTPTS,apad,aresample=48000"] if audio else \
        ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
    run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-i", img, *a,
         "-vf", f"format=yuv420p,loop=-1:1,trim=duration={dur:.3f}", "-t", f"{dur:.3f}",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", "30", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2", tmp])
    os.replace(tmp, out)

def build(d, vo1, w1, vo2, w2):
    ep = json.load(open(os.path.join(d, "episode.json")))
    fr = os.path.join(d, "frames"); seg = os.path.join(d, "segs"); os.makedirs(fr, exist_ok=True); os.makedirs(seg, exist_ok=True)
    jobs, thumb = stills(ep)
    asyncio.run(shoot(jobs, fr, (1920, 1080))); asyncio.run(shoot({"thumbnail": thumb}, d, (1280, 720)))
    parts = segments(ep); vos = [(vo1, json.load(open(w1))), (vo2, json.load(open(w2)))]
    files, t, chapters = [], 0.0, []
    for part, (vo, words) in zip(parts, vos):
        for (kind, k), (s, en) in zip(part, align(part, words)):
            name = "intro" if kind == "intro" else "cta" if kind == "cta" else "outro" if kind == "outro" else f"{kind}{k}"
            dur = en - s + (ANSWER_PAD if kind == "a" else 0)
            if kind in ("intro", "outro") or (kind == "q" and (k == 1 or ep["questions"][k-1]["level"] != ep["questions"][k-2]["level"])):
                label = {"intro": "Start", "outro": "Your score"}.get(kind) or f'{ep["questions"][k-1]["level"]} questions'
                if not chapters or chapters[-1][1] != label:
                    chapters.append((t, label))
            out = os.path.join(seg, f"{len(files):03d}_{name}.mp4"); clip(os.path.join(fr, name + ".png"), dur, out, vo, s, en - s); files.append(out); t += dur
            if kind == "q":
                for c in range(COUNTDOWN, 0, -1):
                    out = os.path.join(seg, f"{len(files):03d}_{name}_c{c}.mp4"); clip(os.path.join(fr, f"{name}_c{c}.png"), 1.0, out); files.append(out); t += 1.0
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
    print(f"{os.path.join(d, 'long_16x9.mp4')}  {t/60:.1f} min\n{ch}")

if __name__ == "__main__":
    if sys.argv[1] == "script":
        write_scripts(sys.argv[2])
    else:
        build(*[os.path.abspath(a) for a in sys.argv[2:7]])
