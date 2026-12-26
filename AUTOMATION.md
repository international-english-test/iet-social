# IET daily social automation — runbook

This file is the instruction set for the daily scheduled run. Owner: Yuce (International Test Limited).
Everything here was approved by the owner on 20 Dec 2026. Do not ask for approval per post: publishing is automatic.

## 0. Setup (every run, fresh workspace)
1. Attach and clone this repo with push access: add_repo(owner="international-english-test", repo="iet-social", access="push"), then clone it.
2. `cd tools && npm install` (fonts). Chrome is at /usr/bin/google-chrome; Python playwright and ffmpeg are preinstalled.
3. Upload-Post profile: `default`. IDs: Facebook page 109408092240695 · LinkedIn org 83033075 · Pinterest board 1079808516845498755.
4. Timezone for everything: Europe/Istanbul.

## 1. What to do each run
Let D = today (Istanbul). Work on D+1 and D+2.
0. **One YouTube video every day** (owner decision, 26 Dec 2026). First check D: if no YouTube video was published today and none is scheduled for today (get_history + list_scheduled), make a Short from today's calendar entry (section 3) and schedule it for YouTube only, today at 17:00, or 90 minutes from now if that is later. Never leave a day without a YouTube video, and never schedule two YouTube videos for one day.
1. Read `calendar.json`. For each of D+1, D+2: if its jobs already exist in `list_scheduled` (match by date + title/campaign slug), skip it. Otherwise produce and schedule it (sections 2–4).
2. If a calendar entry is only a stub (missing title, items, captions, etc.), write the full content first (section 5), save it into `calendar.json`.
3. If D−1 was a quiz day (`layout: quiz`), post its `captions.answer_comment` as a comment on yesterday's quiz feed post on Instagram and Facebook (and LinkedIn if it was posted there). Find the post IDs via get_history / get_status of yesterday's feed job. Use create_comment with confirmed: true (owner approved this permanently). Only once: check the post's comments first.
4. If fewer than 10 future days remain in `calendar.json`, append the next 14 days (section 5).
5. Commit and push every new/changed file (`posts/…`, `calendar.json`) with a short message before scheduling, because posts use raw GitHub URLs.
6. Final message: one short Turkish summary (which days were scheduled, job IDs, any problem). Send it with SendUserMessage only if something failed or needs the owner; otherwise just end.

## 2. Produce a day
- Folder: `posts/<date>-<slug>/`.
- Images: `python3 tools/render.py <slug> posts/<date>-<slug>` → feed_4x5.png, square_1x1.png, story_9x16.png, storyquiz_9x16.png.
- Look at every PNG (Read tool) before using it. Fix overflow/cut-off text by editing content length or CSS, re-render.
- Supported layouts: level, compare, mistakes, phrases, quiz, trust (+ storyquiz). If a stub uses another layout (e.g. `levels`, `reel`), convert it:
  - `reel` (Saturday): re-cut of the `source` post as a short video — copy the source post's content into this entry (same layout), write a new hook title, add `vo` + `vo_anchors`, render, make the video. If the source already has short_9x16.mp4, you may reuse it with a new caption instead.
  - Any other unknown layout: pick the closest supported layout and rewrite the content to fit it.

## 3. Video days
A video is made every day (calendar `video: true` → write `vo` and `vo_anchors`). Where it goes:
- **Mon, Thu, Sat:** all video platforms, as in section 4.
- **Tue, Fri, Sun:** YouTube only (Shorts). The other platforms keep their photo posts and stories, unchanged.
- **Wed:** the weekly long video is that day's YouTube video. Read `youtube/plan.json` (read only): if the episode with `publish` = that date has status `scheduled` or `published`, make no Short. If it does not, make a YouTube-only Short from the quiz entry. Decide this on the run the day before, not two days before.
- Always go by the `publish` date in `youtube/plan.json`: if a long video is ever planned for another weekday, that day needs no Short on YouTube.
Anchors by layout (always 5): level, mistakes, phrases = items 1–4 (a fifth item is spoken with the fourth), then "Take". Compare = level 1, level 2, two comparison lines, then "Take". Trust = steps 1–3, a closing line, then "Take". Quiz = question, options B, C, D, then "Take"; ask viewers to comment their answer and do not say the answer.
1. Voice by content type (owner decision: different voice per content type):
   | Content | Voice | voice_id |
   |---|---|---|
   | CEFR level explainers (mon, fri compare, levels) | David – Deep Documentary Narrator | jvcMcno3QtjOzGtfpjoI |
   | Career / work phrases (thu) | Charlotte – Warm, Clear British RP | pLbOPegmoa1zxRcFjAVP |
   | Certificate & trust (sun) | Daniel – Steady Broadcaster | onwK4e9ZLuTAKqWW03F9 |
   | Mistakes, quiz, quick tips (tue, wed) | Olivia – Warm British Female | pPoztmvzd5p26S3MsNrV |
   | Reel (sat) | same voice as the source post's content type | — |
   Never imitate a real person's voice.
2. VO script: ~55–70 words, plain British English, ends with "Take the International English Test online, in about thirty minutes, and get your CEFR certificate." `vo_anchors` = first word of each spoken segment, one per card reveal (5 anchors).
3. Generate speech with ElevenLabs (creative_generate_speech, the voice above), download the mp3 to `tools/out/<slug>/vo.mp3`. Get word timings with creative_transcribe_audio → save as `words.json` in this format: `[{"text","type":"word","start","end"}…]`.
4. `python3 tools/tighten.py vo.mp3 words.json vo_fast.mp3 words_fast.json 1.15 0.18` (target 23–27 s).
5. `python3 tools/video.py posts/<date>-<slug> tools/out/<slug>/vo_fast.mp3 tools/out/<slug>/words_fast.json <anchors comma-separated>` (needs video_story_s0..s5.png from render; music bed −24 dB and whooshes are built in).
6. Check 3 stills of the mp4 (ffmpeg -ss … -frames:v 1) before scheduling.
7. If audio download or transcription fails: try once more. If it fails again, schedule the photo posts and send the owner a short Turkish message, because that day would have no YouTube video. The next run tries again (section 1, step 0).

## 4. Schedule (upload_photos / upload_video, scheduledDate + timezone Europe/Istanbul)
Media URLs: `https://raw.githubusercontent.com/international-english-test/iet-social/<commit-sha>/posts/<date>-<slug>/<file>` (commit SHA, not `main`, to avoid CDN cache).
UTM: `https://internationalenglishtest.com/english-level-test/?utm_source=<platform>&utm_medium=organic_social&utm_campaign=<slug_with_underscores>` — utm_source must be the real platform (instagram, facebook, linkedin, pinterest, tiktok, youtube, x).
| Time | Job | Platforms | Media | Text |
|---|---|---|---|---|
| 14:00 | Feed | instagram, facebook, linkedin, x, pinterest | feed_4x5.png (x: square_1x1.png if allowed in one job, else feed) | per-platform titles from `captions` (ig, li, x, pin). LinkedIn and Facebook: test link goes in `linkedin_first_comment` / `facebook_first_comment` ("Take the test (about 30 min) → <utm url>"), never in the post text. Pinterest: always send its own description of at most 500 characters (the Instagram caption is too long and the post fails), `pinterest_board_id`, `pinterest_link` = utm url. |
| 14:05 | Story | instagram, facebook (media_type STORIES) | story_9x16.png | title = post title without asterisks |
| 14:10 | Video (Mon, Thu, Sat: all listed platforms · Tue, Fri, Sun: youtube only) | tiktok, instagram (REELS), youtube (Shorts, categoryId 27, public), facebook (REELS), pinterest | short_9x16.mp4 | short hook title + hashtags per platform; description with the utm link of that platform |
| 19:00 | Story quiz | instagram, facebook (STORIES) | storyquiz_9x16.png | title "Daily quiz" |
After scheduling, verify with list_scheduled that every job exists with the right time.

## 5. Writing content
- Weekly series: mon CEFR Explained (one level) · tue Common English Mistakes · wed English Quiz · thu English for Your Career · fri Level vs Level · sat Reel (re-cut of the week's best topic) · sun Certificate & Trust.
- Do not repeat a slug or topic already in `calendar.json` or `posts/`.
- Each entry needs: title (one *word* in asterisks for the red serif), sub, items (layout-specific), cta, story_quiz {level, q, options[4], answer}, captions {ig, li, x, pin} (+ answer_comment for quiz days: "✅ Answer: B) … short rule. Example sentence.").
- Instagram caption ends with "Take the International English Test online in about 30 minutes and get a verifiable CEFR certificate. Link in bio." + 5–6 hashtags. Mention "Comment TEST and we'll send you the link" on about one post in three (an Instagram auto-DM sends the link to anyone who comments TEST).
- English must be correct British English; check every grammar point and every quiz answer twice.

## 6. Copy rules (always)
- Never "official". Never IELTS/TOEFL/Cambridge equivalence. Exact phrase "ALTE Associate Member" if ALTE is mentioned.
- "free" only if the thing is genuinely free (the certificate is not).
- No level/result promise before payment ("see your level instantly" etc.). Durations as "about 30 minutes".
- No negative or warning disclaimers; reassuring tone. Visa/immigration as a use case is fine.
- No fake reviews, testimonials, numbers or urgency (no countdowns, "only today").
- Certificate is "verifiable" (QR code + verification link).

## 7. Safety
- Only post through Upload-Post profile `default`. Never delete or edit posts that are already published.
- Never change Upload-Post settings, auto-DM rules or connected accounts.
- If Upload-Post says a platform needs reconnecting, skip that platform and tell the owner in the summary.
