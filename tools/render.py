"""Render IET social posts from calendar.json into 4:5, 1:1 and 9:16 PNGs (+ reveal states for video).

Usage: python3 render.py <slug> [outdir]
Design follows the IET Social Post design (grey #ECEFF3, navy #0B1F3A, red #B91C1C, Geist / Geist Mono / EB Garamond).
"""
import json, os, re, sys, html, asyncio

HERE = os.path.dirname(os.path.abspath(__file__))
NAVY, RED, BG, MUTED, LINE = "#0B1F3A", "#B91C1C", "#ECEFF3", "#475569", "#E2E8F0"
FONTS = ''.join(f'<link rel="stylesheet" href="file://{HERE}/node_modules/@fontsource/{f}">' for f in [
    'geist/400.css', 'geist/500.css', 'geist/600.css', 'geist/700.css', 'geist-mono/600.css',
    'eb-garamond/500.css', 'eb-garamond/600-italic.css'])
LOGO = f"file://{HERE}/assets/logo-navy.webp"
SIZES = {"feed": (1080, 1350), "square": (1080, 1080), "story": (1080, 1920)}
TAGS = {"mon": "CEFR EXPLAINED", "tue": "COMMON MISTAKES", "wed": "ENGLISH QUIZ", "thu": "ENGLISH FOR WORK",
        "fri": "CEFR EXPLAINED", "sun": "VERIFIED CERTIFICATE"}

ICONS = {
 "plane": '<path d="M17.8 19.2 16 11l3.5-3.5C21 6 21.5 4 21 3c-1-.5-3 0-4.5 1.5L13 8 4.8 6.2c-.5-.1-.9.1-1.1.5l-.3.5c-.2.5-.1 1 .3 1.3L9 12l-2 3H4l-1 1 3 2 2 3 1-1v-3l3-2 3.5 5.3c.3.4.8.5 1.3.3l.5-.2c.4-.3.6-.7.5-1.2z"/>',
 "chat": '<path d="M14 9a2 2 0 0 1-2 2H6l-4 4V4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2z"/><path d="M18 9h2a2 2 0 0 1 2 2v11l-4-4h-6a2 2 0 0 1-2-2v-1"/>',
 "cart": '<circle cx="8" cy="21" r="1"/><circle cx="19" cy="21" r="1"/><path d="M2.05 2.05h2l2.66 12.42a2 2 0 0 0 2 1.58h9.78a2 2 0 0 0 1.95-1.57l1.65-7.43H5.12"/>',
 "book": '<path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20"/>',
 "brief": '<rect width="20" height="14" x="2" y="7" rx="2"/><path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/>',
 "qr": '<rect width="5" height="5" x="3" y="3" rx="1"/><rect width="5" height="5" x="16" y="3" rx="1"/><rect width="5" height="5" x="3" y="16" rx="1"/><path d="M21 16h-3a2 2 0 0 0-2 2v3M21 21v.01M12 7v3a2 2 0 0 1-2 2H7M3 12h.01M12 3h.01M12 16v.01M16 12h1M21 12v.01M12 21v-1"/>',
 "star": '<path d="M11.5 2.3a.5.5 0 0 1 1 0l2.3 4.7 5.2.8a.5.5 0 0 1 .3.9l-3.8 3.6.9 5.2a.5.5 0 0 1-.8.6L12 15.6l-4.6 2.5a.5.5 0 0 1-.8-.6l.9-5.2-3.8-3.6a.5.5 0 0 1 .3-.9l5.2-.8z"/>',
}
def icon(name, color, size=48):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.6" '
            f'stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')
CHECK = lambda c: f'<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" style="flex:none;margin-top:4px"><path d="M20 6 9 17l-5-5"/></svg>'
CROSS = f'<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{RED}" stroke-width="2.4" stroke-linecap="round" style="flex:none;margin-top:4px"><path d="M18 6 6 18M6 6l12 12"/></svg>'
GLOBE = f'<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#334155" stroke-width="1.6"><circle cx="12" cy="12" r="10"/><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20M2 12h20"/></svg>'
e = html.escape

def title_html(t):
    """Words wrapped in *asterisks* get the red serif italic treatment, e.g. 'A2 or *B1?*'."""
    parts = re.split(r'(\*[^*]+\*)', t)
    return ''.join(f'<em class="it">{e(x[1:-1])}</em>' if x.startswith('*') else e(x) for x in parts)

def card(lv, name, ic, items, dark, cls, reveal=False):
    fg, sub, line, chk, icbg = ("#fff", "#CBD5E1", "rgba(255,255,255,.12)", "#F4A8A8", "#1C3256") if dark else (NAVY, MUTED, LINE, RED, "#E8EEF8")
    rows = ''.join(f'<div class="row{(" r"+str(min(n+1,4))) if reveal else ""}" style="border-top:1px solid {line}">{CHECK(chk)}<span>{e(i)}</span></div>' for n, i in enumerate(items))
    return (f'<div class="card {cls}" style="background:{NAVY if dark else "#fff"};color:{fg}">'
            f'<div class="chead"><div><div class="lv">{e(lv)}</div><div class="lname" style="color:{sub}">{e(name)}</div></div>'
            f'<div class="ico" style="background:{icbg}">{icon(ic, fg)}</div></div>{rows}</div>')

def body(p, fmt):
    L = p["layout"]
    if L == "compare":
        a, b = p["a"], p["b"]
        main = f'<div class="grid2 r1">{card(a["level"], a["name"], a["icon"], a["items"], False, "r1")}{card(b["level"], b["name"], b["icon"], b["items"], True, "r2")}</div>'
        head = title_html(p["title"])
    elif L == "level":
        main = card(p["level"], p["name"], p.get("icon", "star"), p["items"], True, "wide", reveal=True)
        head = title_html(p["title"])
    elif L in ("mistakes", "phrases"):
        rows = []
        for i, (x, y) in enumerate(p["items"]):
            if L == "mistakes":
                rows.append(f'<div class="mrow r{min(i+1,4)}"><div class="bad">{CROSS}<span>{e(x)}</span></div><div class="good">{CHECK(RED)}<span>{e(y)}</span></div></div>')
            else:
                rows.append(f'<div class="mrow r{min(i+1,4)}"><div class="ask">{e(x)}</div><div class="say">“{e(y)}”</div></div>')
        main = f'<div class="mlist">{"".join(rows)}</div>'
        head = title_html(p["title"])
    elif L == "quiz":
        opts = ''.join(f'<div class="opt r{min(i+1,4)}"><b>{"ABCD"[i]}</b><span>{e(o)}</span></div>' for i, o in enumerate(p["options"]))
        main = f'<div class="qcard r1"><div class="qlv">{e(p["level"])} LEVEL</div><div class="q">{e(p["q"])}</div></div><div class="opts">{opts}</div>'
        head = title_html(p["title"])
    elif L == "trust":
        steps = ''.join(f'<div class="step r{i+1}"><div class="num">{i+1}</div><span>{e(s)}</span></div>' for i, s in enumerate(p["items"]))
        main = f'<div class="trust"><div class="tico">{icon("qr", NAVY, 110)}</div>{steps}</div>'
        head = title_html(p["title"])
    elif L == "storyquiz":
        opts = ''.join(f'<div class="opt"><b>{"ABCD"[i]}</b><span>{e(o)}</span></div>' for i, o in enumerate(p["options"]))
        main = f'<div class="qcard"><div class="qlv">{e(p["level"])} LEVEL</div><div class="q">{e(p["q"])}</div></div><div class="opts">{opts}</div><div class="reply">Reply with A, B, C or D · answer tomorrow</div>'
        head = title_html("Daily English *challenge*")
    else:
        raise ValueError(L)
    sub = f'<p class="sub">{e(p["sub"])}</p>' if p.get("sub") else ""
    tag = "DAILY QUIZ" if L == "storyquiz" else TAGS.get(p["series"], "ENGLISH")
    foot_l = p.get("foot") if fmt == "square" and p.get("foot") else (p.get("cta") if fmt != "story" else "Save this for later")
    btn = f'<div class="btnwrap r5"><div class="btn">{e(p.get("story_btn", "Get your CEFR certificate →"))}</div></div>' if fmt == "story" and L != "storyquiz" else ""
    return f'''<div class="page {fmt} {L}"><div class="bar"><i></i><i></i></div>
<div class="top"><img src="{LOGO}"><div class="tag">{e(tag)}</div></div>
<h1>{head}</h1>{sub}<div class="main">{main}</div>{btn}
<div class="foot"><div class="fl">{e(foot_l or "")}</div><div class="fr">{GLOBE}internationalenglishtest.com</div></div></div>'''

CSS = f"""*{{box-sizing:border-box;margin:0}}body{{margin:0;background:{BG}}}
.page{{position:relative;overflow:hidden;background:{BG};font-family:Geist,sans-serif;color:{NAVY};display:flex;flex-direction:column;padding:86px 72px 56px}}
.feed{{width:1080px;height:1350px}}.square{{width:1080px;height:1080px;padding:64px 64px 44px}}.story{{width:1080px;height:1920px;padding:200px 72px 240px}}
.bar{{position:absolute;top:0;left:0;right:0;height:14px;display:flex}}.bar i:first-child{{flex:7;background:{NAVY}}}.bar i:last-child{{flex:3;background:{RED}}}
.top{{display:flex;justify-content:space-between;align-items:center}}.top img{{height:64px}}
.tag{{font-family:'Geist Mono',monospace;font-weight:600;font-size:22px;letter-spacing:.14em;background:#fff;border:1px solid #D5DCE6;border-radius:9999px;padding:14px 26px}}
h1{{margin:52px 0 0;font-weight:700;font-size:104px;line-height:.98;letter-spacing:-.045em}}
.square h1{{font-size:88px;margin-top:40px}}
h1 .it{{font-family:'EB Garamond',Georgia,serif;font-style:italic;font-weight:600;font-size:1.12em;letter-spacing:-.02em;color:{RED}}}
.sub{{margin-top:26px;font-size:32px;line-height:1.4;color:{MUTED};max-width:920px}}.square .sub{{font-size:28px;margin-top:18px}}
.main{{margin-top:44px;flex:1 1 auto}}.square .main{{margin-top:30px}}
.grid2{{display:grid;grid-template-columns:1fr 1fr;gap:28px}}
.card{{border-radius:24px;padding:34px 34px 26px;box-shadow:0 1px 3px rgba(11,31,58,.04),0 18px 40px -12px rgba(11,31,58,.18)}}
.chead{{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:22px}}
.lv{{font-weight:700;font-size:92px;line-height:.95;letter-spacing:-.04em}}.lname{{margin-top:10px;font-weight:500;font-size:21px;letter-spacing:.08em}}
.ico{{width:104px;height:104px;border-radius:9999px;display:flex;align-items:center;justify-content:center}}
.row{{display:flex;gap:14px;padding:20px 0;font-size:27px;line-height:1.36}}
.wide .row{{font-size:32px;padding:18px 0}}.wide .lv{{font-size:110px}}.square .wide .row{{font-size:23px;padding:10px 0}}
.square .row{{font-size:21px;padding:10px 0}}.square .lv{{font-size:66px}}.square .ico{{width:84px;height:84px}}.square .card{{padding:26px 28px 18px}}
.mlist{{display:flex;flex-direction:column;gap:20px}}.mrow{{background:#fff;border-radius:20px;padding:30px 30px;display:grid;grid-template-columns:1fr 1fr;gap:20px;box-shadow:0 10px 30px -14px rgba(11,31,58,.2)}}
.bad,.good{{display:flex;gap:12px;font-size:32px;line-height:1.3}}.bad span{{text-decoration:line-through;text-decoration-color:{RED};color:#64748B}}.good span{{font-weight:600}}
.phrases .mrow{{grid-template-columns:1fr;gap:6px}}.ask{{font-family:'Geist Mono',monospace;font-size:22px;letter-spacing:.06em;color:{RED};text-transform:uppercase}}.say{{font-size:35px;font-weight:600;line-height:1.3}}
.feed.phrases .mrow{{padding:22px 32px}}.feed.phrases .mlist{{gap:16px}}.feed.phrases .say{{font-size:32px}}.square .mrow{{padding:14px 22px;gap:4px}}.square .mlist{{gap:12px}}.square .bad,.square .good{{font-size:22px}}.square .say{{font-size:24px}}.square .ask{{font-size:16px}}
.qcard{{background:{NAVY};color:#fff;border-radius:24px;padding:56px 52px}}.qlv{{font-family:'Geist Mono',monospace;font-size:22px;letter-spacing:.14em;color:#F4A8A8}}
.q{{margin-top:22px;font-size:64px;font-weight:600;line-height:1.2;letter-spacing:-.02em}}
.opts{{margin-top:26px;display:grid;grid-template-columns:1fr 1fr;gap:20px}}.opt{{background:#fff;border-radius:18px;padding:38px 34px;font-size:42px;display:flex;gap:18px;align-items:center;box-shadow:0 10px 30px -14px rgba(11,31,58,.2)}}
.opt b{{font-family:'Geist Mono',monospace;color:{RED};font-size:26px}}
.square .q{{font-size:40px}}.square .qcard{{padding:30px 34px}}.square .opt{{padding:18px 22px;font-size:28px}}
.story.storyquiz .main{{margin-top:70px}}.story.storyquiz .q{{font-size:80px}}.story.storyquiz .qcard{{padding:70px 60px}}.story.storyquiz .opt{{font-size:52px;padding:52px 40px}}.story.storyquiz .opts{{gap:24px;margin-top:30px}}.story.storyquiz .story h1{{font-size:120px}}.story .sub{{font-size:36px}}.story .row{{font-size:34px;padding:26px 0}}.story .wide .row{{font-size:36px;padding:22px 0}}.story .wide .lv{{font-size:120px}}.story .mrow{{padding:28px 32px}}.story .mlist{{gap:20px}}.story .say{{font-size:38px}}.story .ask{{font-size:26px}}.story .bad,.story .good{{font-size:36px}}.story .grid2 .row{{font-size:30px}}.reply{{font-size:36px;margin-top:50px}}.reply{{margin-top:34px;font-size:30px;color:{MUTED};text-align:center}}
.trust{{background:#fff;border-radius:24px;padding:40px 44px;box-shadow:0 18px 40px -12px rgba(11,31,58,.18)}}.tico{{margin-bottom:10px}}
.step{{display:flex;gap:22px;align-items:center;padding:24px 0;border-top:1px solid {LINE};font-size:32px}}.num{{flex:none;width:56px;height:56px;border-radius:9999px;background:{NAVY};color:#fff;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:26px}}
.square .step{{font-size:25px;padding:14px 0}}.square .trust{{padding:28px 34px}}.square .tico svg{{width:70px;height:70px}}
.btnwrap{{display:flex;justify-content:center;margin-top:30px}}.btn{{background:{RED};color:#fff;border-radius:9999px;padding:28px 56px;font-weight:600;font-size:34px;box-shadow:0 8px 32px -6px rgba(185,28,28,.35)}}
.foot{{margin-top:28px;padding-top:26px;border-top:2px solid {NAVY};display:flex;justify-content:space-between;align-items:center}}
.fl{{font-weight:700;font-size:30px;color:{RED}}}.square .fl{{color:{NAVY};font-size:28px}}.fr{{display:flex;align-items:center;gap:12px;font-size:28px;color:#334155}}
"""

def page_html(p, fmt):
    return f'<!doctype html><html lang="en-GB"><head><meta charset="utf-8">{FONTS}<style>{CSS}</style></head><body>{body(p, fmt)}</body></html>'

async def shoot(jobs, outdir, states=False):
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        br = await pw.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"))
        for name, p, fmt in jobs:
            w, h = SIZES[fmt]
            pg = await br.new_page(viewport={"width": w, "height": h})
            path = os.path.join(outdir, f"_{name}.html"); open(path, "w").write(page_html(p, fmt))
            await pg.goto("file://" + path); await pg.evaluate("document.fonts.ready"); await pg.wait_for_timeout(400)
            await pg.screenshot(path=os.path.join(outdir, f"{name}.png"))
            if states:  # reveal states for video: r1..r4 groups appear one by one
                for st in range(6):
                    await pg.evaluate(f"""()=>{{for(let i=1;i<=5;i++)document.querySelectorAll('.r'+i).forEach(el=>el.style.opacity=(i<={st})?1:0)}}""")
                    await pg.wait_for_timeout(80)
                    await pg.screenshot(path=os.path.join(outdir, f"{name}_s{st}.png"))
            await pg.close(); os.remove(path)
        await br.close()

def render(slug, outdir, cal=None):
    cal = cal or json.load(open(os.path.join(HERE, "..", "calendar.json")))
    p = next(x for x in cal["posts"] if x["slug"] == slug)
    os.makedirs(outdir, exist_ok=True)
    jobs = [("feed_4x5", p, "feed"), ("square_1x1", p, "square"), ("story_9x16", p, "story")]
    if p.get("story_quiz"):
        sq = dict(p["story_quiz"], layout="storyquiz", series=p["series"])
        jobs.append(("storyquiz_9x16", sq, "story"))
    asyncio.run(shoot(jobs, outdir))
    if p.get("vo"):
        asyncio.run(shoot([("video_story", p, "story")], outdir, states=True))
    return p

if __name__ == "__main__":
    s = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "out", s)
    render(s, out); print(out)
