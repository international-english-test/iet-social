# IET YouTube long videos — weekly runbook

Separate from the daily social plan. **Never edit AUTOMATION.md, calendar.json or the daily scheduled task.**
YouTube only, Upload-Post profile `default` (channel @internationalenglishleveltest). One video per week, published at **17:00 Europe/Istanbul on the `publish` date in `youtube/plan.json`** (a Wednesday). The daily Shorts leave that day free for it, so never move the video to another day.

## Decisions (Yuce, 21 Dec 2026)
- Goal: views, showing up in search, informative. Four types, rotated by `youtube/plan.json`: `explainer` (a level or the CEFR), `mistakes` (common mistakes, wrong → right), `quiz` (score-free questions with answers), `certificate` (how to prove your level, QR verification).
- Length **3–4 minutes** (about 480–620 words of narration). Do not make them longer.
- **No level estimate, no score bands, no "find your level / see your level"** — the paid test gives the level. Quizzes have no score-to-level table.
- Voice from episode 2: **Alistair** (`l30f87tf05uxyknGdDw6`, eleven_v4, one take each). Write CEFR as "C-E-F-R" in narration (slides keep "CEFR"). Do not start a slide's narration with C-E-F-R (timing match uses its first words).
- **Approval:** episodes 1–4 go to Yuce before publishing. From episode 5 publish without asking unless `approval_required_until_episode` in plan.json is raised.

## Copy rules (every slide, narration, title, description)
No "official". No "free" (the test is paid). No result or level promise before payment. Durations as "about 30 minutes". No warning/negative disclaimers. Accreditation exactly "ALTE Associate Member". No IELTS/TOEFL/Cambridge equivalence or acceptance claims. No fake reviews, stats or urgency; only real figures 135,000+ certificates and 210+ countries. Visa/immigration wording is fine. British spelling.

## Weekly run
1. Read `youtube/plan.json`; take the first episode with status `queued`. Folder: `youtube/<publish date>-<slug>/`.
2. Write `episode.json` in the explainer format (see `youtube/2026-12-23-cefr-levels-explained/episode.json`): `format`, `code`, `title`, `tag`, `thumb {line1, accent, badge}`, `tags`, `campaign` (= type), `desc_intro`, `slides[]`.
   Slide types: `title`, `ladder` (+`groups`), `level` (`lvl`,`name`,`can[3]`,`ex`), `points` (`h`,`points[]`), `fix` (`label`,`wrong`,`right`,`why`), `quiz` (`n`,`level`,`q` with `___`,`options[4]`,`answer`,`explain`; a second copy with `"reveal": true` for the answer), `cta` (exactly one, mid-video), `outro`. Every slide has `vo`; `chapter` starts a YouTube chapter.
   - mistakes: title → 10 × `fix` (cta after the 5th) → outro. quiz: title → 8–10 × (quiz + reveal) (narration of the question ends "Pause the video if you need more time.") → outro. certificate: title → points slides → cta → outro.
   - Grammar and examples must be correct British English; double-check every answer key.
3. `python3 tools/yt_explainer.py script <dir>` → two scripts (split after the cta). Generate each with ElevenLabs creative_generate_speech (voice above, generations_count 1, same flow), download the mp3s to `tools/out/<slug>/vo1.mp3`, `vo2.mp3`, transcribe each with creative_transcribe_audio (connect_from the speech node) and save the `words` arrays as `words1.json`, `words2.json`.
4. Rendering needs Chrome: if /usr/bin/google-chrome is missing, run `python3 -m playwright install chromium` and set `CHROME` to that chromium binary. Then `python3 tools/yt_explainer.py build <dir> tools/out/<slug>/vo1.mp3 tools/out/<slug>/words1.json tools/out/<slug>/vo2.mp3 tools/out/<slug>/words2.json` → `long_16x9.mp4`, `thumbnail.png`, `chapters.txt`, `description.txt`. Check 4–6 stills (ffmpeg -ss) and that the length is 3–4 minutes. Delete `frames/` and `segs/`.
5. Commit and push `<dir>` (mp4, thumbnail, episode.json, description.txt, chapters.txt) and plan.json. Media URL: `https://raw.githubusercontent.com/international-english-test/iet-social/<commit-sha>/<dir>/<file>`.
6. If the episode needs approval: set status `built`, send Yuce the mp4, thumbnail and description (SendUserFile + a one-line Turkish summary), and stop. When he approves in that session, continue with step 7. If he asks for changes, fix and resend.
7. Schedule with Upload-Post `upload_video`: user `default`, platforms `["youtube"]`, `scheduledDate` = publish date 17:00, `timezone` Europe/Istanbul, title = episode title, description = description.txt, `firstComment` = "Take the International English Test online (about 30 min) and get a verifiable CEFR certificate: <utm url>", platformOptions `{youtubePrivacyStatus: "public", youtubeThumbnailUrl, youtubeTags, youtubeCategoryId: "27", youtubeDefaultLanguage: "en", youtubeDefaultAudioLanguage: "en", youtubeSelfDeclaredMadeForKids: false}`. Set status `scheduled` with the request_id, commit plan.json.
8. If a step fails (speech, transcription, build, upload): do not publish a half-made video; leave status as is, and report what failed in one line.

UTM: `https://internationalenglishtest.com/?utm_source=youtube&utm_medium=video&utm_campaign=<type>&utm_content=yt_<code>`
