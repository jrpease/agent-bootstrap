# Video production playbook

Checked 2026-11-30, from a research pass against primary sources where they exist; a source
marked *secondary* or *via summary* below is weaker. Refresh it on purpose, not per job.

Three things to know before using it:

- **Platforms publish shape, length and AI-label rules. None publishes a loudness target.**
  Every Destinations entry below says so, and the plan uses the fallback: −14 LUFS integrated,
  −2 dBTP true peak. −14 is a measured YouTube playback reference, not a platform spec; the
  best-supported standard for phone-heavy streams is EBU R 128 s2's −20 to −16 LUFS, with base
  R 128's −1 dBTP true-peak ceiling (s2 itself leaves true peak to device-side limiting).
- **Safe areas and hook timings are published only for ads.** Using them for organic posts is
  a convention, and the plan should say so.
- **Plain captions are the defensible default.** No primary source says word-by-word animated
  captions are the short-form norm; the BBC, the only primary vertical-video caption guide,
  calls word-building captions a last resort.

## How to choose the job type

Pick by what carries the video:

- **Talking head:** one person speaking to camera; the words are the content.
- **Explainer / tutorial:** teaching a process or idea; structure and clarity matter more
  than energy. Usually long-form.
- **Social short:** native to a vertical feed, under 3 minutes, built to stop a scroll.
- **Product promo:** selling one product or offer; a paid placement is likely.
- **Montage / sizzle:** many short shots cut to music or rhythm; no single speaker.

A vertical ad for a product is a product promo delivered to a short-form destination: use
the job type for structure and the destination for shape, captions and labels.

## Talking head

- **Cuts serve the thought.** Murch's Rule of Six ranks emotion, then story, then rhythm
  above visual continuity, so a jump cut that keeps the thought moving beats a smooth one
  that doesn't ([Murch, via UT RTF wiki](https://cloud.wikis.utexas.edu/wiki/spaces/rtf318/pages/80022510/Murch+s+Rule+of+Six)).
  Silence cuts plus a transcript-driven pass to drop fluffed takes is the core edit.
- **Hook.** For ads, open on the face (Google's ABCDs, [playbook PDF](https://thinkwithgoogle.com/_qs/documents/15987/ABCDs_PDFPlaybook_April2022_Final.pdf),
  via summary: the PDF wasn't opened).
  TikTok notes "quick demos with captions often outperform talking-head promos" ([TikTok video ad guide](https://ads.tiktok.com/business/ms/guides/video-advertising-guide)),
  so cut to the demo early when there is one.
- **Captions.** On 9:16, faces sit in the top half: captions go "a little higher up, though
  still generally in the lower third" ([BBC subtitle guidelines](https://www.bbc.co.uk/accessibility/forproducts/guides/subtitles/)),
  above the platform's bottom band.
- **Generated shots.** Low value, high risk. A generated or altered real person saying
  something they didn't is labelled on every platform ([YouTube disclosure](https://support.google.com/youtube/answer/14328491?hl=en)).
  Prefer none.

## Explainer / tutorial

- **Structure.** On YouTube, chapters: first at 00:00, at least 3, each at least 10 s
  ([YouTube chapters](https://support.google.com/youtube/answer/9884579?hl=en)). The retention
  report's "Intro" is the share still watching at 30 s, so the payoff promise lands inside
  30 s ([YouTube retention](https://support.google.com/youtube/answer/9314415?hl=en)).
- **Captions.** Broadcast rules: 160–180 words per minute, at most 2 lines on 16:9, don't
  straddle a shot change ([BBC](https://www.bbc.co.uk/accessibility/forproducts/guides/subtitles/));
  42 characters per line ([Netflix timed text guide](https://partnerhelp.netflixstudios.com/hc/en-us/articles/217350977-English-USA-Timed-Text-Style-Guide)).
- **Generated shots.** The best fit of the five jobs. Diagrams, illustrative inserts and
  stylised B-roll are "unrealistic" and need no label on YouTube; a realistic depiction of a
  real place or event that didn't happen does ([YouTube disclosure](https://support.google.com/youtube/answer/14328491?hl=en)).

## Social short

- **Length.** Reels are recommended to non-followers up to 3 min ([Instagram creators blog](https://creators.instagram.com/blog/the-latest-with-instagram?));
  Shorts are capped at 3 min, and a Short over 1 min with any copyright claim is blocked
  worldwide ([YouTube Shorts](https://support.google.com/youtube/answer/15424877?hl=en)); TikTok
  pays Creator Rewards only over 1 min ([TikTok newsroom](https://newsroom.tiktok.com/introducing-the-new-creator-rewards-program?lang=en)).
  Licensed music on a Short: stay under 60 s.
- **Hook.** No platform publishes an organic number. TikTok's ad guidance (proposition in
  3 s, hook in 6 s) is the only primary figure ([TikTok creative best practices](https://ads.tiktok.com/help/article/creative-best-practices?lang=en)).
- **Captions.** Plain, up to 3 lines on 9:16, about 25 characters per line, line height
  3.9–4.5% of frame height ([BBC](https://www.bbc.co.uk/accessibility/forproducts/guides/subtitles/)).
  For on-screen text overlays, TikTok suggests 5–10 words per second.
- **Generated shots.** Transitions and stylised effects need no label; realistic generated
  scenes do, and every platform auto-labels media carrying C2PA (Content Credentials)
  metadata ([TikTok newsroom](https://newsroom.tiktok.com/more-ways-to-spot-shape-and-understand-ai-content?lang=en)).

## Product promo

- **Length and pacing.** TikTok: "21–34 seconds performs best", skip long intros and logo
  animations, jump straight to the value ([TikTok video ad guide](https://ads.tiktok.com/business/ms/guides/video-advertising-guide)).
- **Hook and brand.** Proposition in the first 3 s ([TikTok](https://ads.tiktok.com/help/article/creative-best-practices?lang=en));
  2+ shots in the first 5 s, brand early for recall and later for consideration ([Google ABCDs](https://thinkwithgoogle.com/_qs/documents/15987/ABCDs_PDFPlaybook_April2022_Final.pdf),
  via summary).
- **Loudness.** A promo is where a short-term ceiling matters: EBU R 128 s1 caps short-term
  loudness at −18 LUFS for its −23 target, i.e. +5 LU ([EBU R 128 s1](https://tech.ebu.ch/docs/r/r128s1.pdf)).
  Applying the same +5 LU above a social target is an inference, not something s1 states.
  Keep music beds from running far above the dialogue.
- **Generated shots.** In paid placements a generated hero shot means a visible label: TikTok
  ads need the "AI-generated content" disclaimer ([TikTok ad disclaimers](https://ads.tiktok.com/help/article/about-ad-disclaimers-in-tiktok-ads-manager?lang=en)),
  and Meta puts the label next to "Sponsored" when a photorealistic AI person appears
  ([Meta, updated 2026-06-01](https://about.fb.com/news/2025/02/gen-ai-transparency-metas-ads-products/)).
  Say so in the plan.

## Montage / sizzle

- **Cut rhythm.** No primary source sets cuts per second. Rhythm ranks below emotion and
  story ([Murch, via UT RTF wiki](https://cloud.wikis.utexas.edu/wiki/spaces/rtf318/pages/80022510/Murch+s+Rule+of+Six)):
  drop a beat-aligned cut that breaks the line. Beat-synced cutting is "not yet" in this skill.
- **Loudness.** Music-heavy, so integrated loudness misleads; the R 128 s1 short-term ceiling
  is the control ([EBU R 128 s1](https://tech.ebu.ch/docs/r/r128s1.pdf)).
- **Generated shots.** Most useful here: extensions, fills and abstract transitions. Invented
  realistic scenes of real places get labelled; on YouTube, AI music that is the main focus
  also needs disclosure ([YouTube disclosure](https://support.google.com/youtube/answer/14328491?hl=en)).

## Generated shots and AI labels

| Use | YouTube | TikTok | Instagram |
|---|---|---|---|
| Stylised insert, unrealistic transition | No label | No label | No label |
| Realistic B-roll of a scene that didn't happen | Disclose | Label | Label |
| Extension of real footage of a real place or event | Disclose | Label if realistic | Label if photorealistic |
| AI voice that sounds real | Disclose if a real person is made to say something | Label | Label |
| Anything carrying C2PA "AI" metadata | Auto-labelled | Auto-labelled | Auto-detected |

Sources: [YouTube](https://support.google.com/youtube/answer/14328491?hl=en),
[TikTok Community Guidelines](https://www.tiktok.com/community-guidelines/en/integrity-authenticity),
[Meta](https://about.fb.com/news/2024/02/labeling-ai-generated-images-on-facebook-instagram-and-threads/).
The plan names which generated shots will need a label. Never strip C2PA from a realistic shot:
that's non-disclosure.

## Destinations

Caption placement uses libass script units for SRT (a 384 × 288 frame; see the skill's gotcha):
`MarginV ≈ 288 × (fraction of height clear at the bottom)`, `MarginL`/`MarginR ≈ 384 × (fraction
of width clear at that side)`.

### Instagram Reels

- **Loudness:** no published target, use the fallback ([Meta Reels ads spec](https://www.facebook.com/business/ads-guide/update/video/instagram-reels)
  says only "sound optional but strongly recommended").
- **Shape:** 9:16; ads recommend 1440×2560.
- **Safe area (ads; the convention for organic):** keep 14% top, 35% bottom and 6% each side
  clear ([Meta Reels ads spec](https://www.facebook.com/business/ads-guide/update/video/instagram-reels)).
  Captions: `MarginV ≈ 101` (35% of 288), `MarginL`/`MarginR ≈ 23` (6% of 384).
- **Length:** up to 3 min reaches non-followers ([Instagram creators blog](https://creators.instagram.com/blog/the-latest-with-instagram?)); ads up to 15 min.
- **Hook:** no primary figure.
- **AI label:** photorealistic video or realistic audio must be disclosed ("AI info"), with
  penalties possible ([Meta](https://about.fb.com/news/2024/04/metas-approach-to-labeling-ai-generated-content-and-manipulated-media/)).

### TikTok

- **Loudness:** no published target, use the fallback (the In-Feed ad spec has no audio
  section: [TikTok In-Feed spec](https://ads.tiktok.com/resources/help/article/tiktok-auction-in-feed-ads?lang=en-GB)).
- **Shape:** 9:16.
- **Safe area:** TikTok ships template files, not numbers. A measurement of the official
  template at 1080×1920 gives top 240 px, bottom 660 px, sides 120 px, plus a 180 px column on
  the right for buttons ([ManyPixels, secondary](https://www.manypixels.co/blog/social-media-design/tiktok-ad-specs)).
  Captions: `MarginV ≈ 99` (660/1920 of 288), `MarginL ≈ 43` (120/1080 of 384) and
  `MarginR ≈ 107` (the 120 px side plus the 180 px column, of 384).
- **Length:** 3 min for every creator, 5 or 10 min for some ([TikTok posting API guide](https://developers.tiktok.com/docs/en/content-posting-api-media-transfer-guide));
  ads 21–34 s recommended.
- **Hook:** proposition in 3 s, hook in 6 s (ads guidance only).
- **AI label:** realistic scenes or people must be labelled ([TikTok Community Guidelines](https://www.tiktok.com/community-guidelines/en/integrity-authenticity));
  ads need the disclaimer toggle.

### YouTube

- **Loudness:** no published target, use the fallback. YouTube turns loud content down
  toward about −14 LUFS and doesn't turn quiet content up (a practitioner measurement:
  [Production Advice](https://productionadvice.co.uk/stats-for-nerds/)); its encoding page says
  nothing on loudness ([YouTube encoding](https://support.google.com/youtube/answer/1722171?hl=en)).
- **Shape:** 16:9 long-form; Shorts square or vertical.
- **Safe area:** none published. Captions in the central 90% × 75% on 16:9 ([BBC](https://www.bbc.co.uk/accessibility/forproducts/guides/subtitles/)).
- **Length:** Shorts up to 3 min ([YouTube Shorts](https://support.google.com/youtube/answer/15424877?hl=en)).
- **Hook:** long-form "Intro" retention is measured at 30 s ([YouTube retention](https://support.google.com/youtube/answer/9314415?hl=en)).
- **AI label:** realistic altered or synthetic content must be disclosed; under the player on
  long-form, an overlay on Shorts ([YouTube blog, 2026-05-27](https://blog.youtube/news-and-events/improving-ai-labels-for-viewers-and-creators/)).
