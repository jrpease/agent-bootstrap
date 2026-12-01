// Dated champion table: which wired route wins each capability axis. This object is the
// swap point when refreshing against the live leaderboards. `studio-gen models` prints it,
// and the video-production skill reads it from `models --json`. The CLI's own default
// (DEFAULT_MODEL in resolve.mjs) deliberately does not follow it.
export const CHAMPIONS = {
  date: '2026-11-30',
  source: 'artificialanalysis.ai/video/leaderboard (text-to-video, image-to-video), '
    + '/image/leaderboard/text-to-image; text-in-image, char-consistency, dialogue-human '
    + 'and budget-draft kept from 2026-07 (no leaderboard measures them)',
  // Ranks on 2026-11-30 — text-to-video: Seedance 2.0 #14, Veo 3.1 #30; image-to-video:
  // Seedance 2.0 #5, Veo 3.1 #31; text-to-image: GPT Image 2 #6, Nano Banana Pro #19.
  // Kling v3 Standard is on neither video board (only Kling 3.0 Pro), so it keeps budget-draft.
  axes: {
    'text-in-image': 'gpt-image',
    'char-consistency': 'gpt-image',
    'photoreal-hero': 'gpt-image',
    'image-to-video': 'seedance',
    'top-fidelity': 'seedance',
    'dialogue-human': 'veo',
    'budget-draft': 'kling',
  },
}

// Note: the native-audio axis (Omni Flash) is not wired — it is not a long-running
// generateVideos model, so the current geminiVideo adapter can't drive it. Follow-up.
// `magnific` is the same model via the Magnific API: an account with a magnific
// key uses it instead of fal (see video.mjs).
// Video routes also carry what the model accepts, checked before a key is read (#88, #98):
// `seconds` the allowed lengths, `ratios` the allowed --ratio values, and `imageModelId`
// the fal endpoint that takes a start frame (and an end frame). Lengths and ratios are the
// same on fal and Magnific for each model. A Magnific entry without `images` can't take
// --from, so pickProvider uses fal for it (Magnific's Kling only documents image URLs).
// Verified against each provider's API docs, 2026-10-09.
const range = (a, b) => Array.from({ length: b - a + 1 }, (_, i) => a + i)

export const ROUTES = {
  'nano-banana': { provider: 'gemini', kind: 'image', modelId: 'gemini-3-pro-image' },
  'gpt-image':   { provider: 'openai', kind: 'image', modelId: 'gpt-image-2' },
  'seedance':    { provider: 'fal',    kind: 'video', modelId: 'bytedance/seedance-2.0/text-to-video',
                 imageModelId: 'bytedance/seedance-2.0/image-to-video',
                 seconds: range(4, 15), ratios: ['21:9', '16:9', '4:3', '1:1', '3:4', '9:16'],
                 magnific: { create: 'video/seedance-2-pro-1080p', poll: 'video/seedance-2-pro', durationAs: 'number', images: true,
                   ratios: { '21:9': 'film_horizontal_21_9', '16:9': 'widescreen_16_9', '4:3': 'classic_4_3',
                             '1:1': 'square_1_1', '3:4': 'traditional_3_4', '9:16': 'social_story_9_16' } } },
  'kling':       { provider: 'fal',    kind: 'video', modelId: 'fal-ai/kling-video/v3/standard/text-to-video',
                 imageModelId: 'fal-ai/kling-video/v3/standard/image-to-video',
                 seconds: range(3, 15), ratios: ['16:9', '9:16', '1:1'],
                 magnific: { create: 'video/kling-v3-std', poll: 'video/kling-v3', durationAs: 'string' } },
  'veo':         { provider: 'gemini', kind: 'video', modelId: 'veo-3.1-generate-preview',
                 seconds: [4, 6, 8], ratios: ['16:9', '9:16'] },
}

export function route(model) {
  const r = ROUTES[model]
  if (!r) {
    throw new Error(`Unknown --model "${model}". Known: ${Object.keys(ROUTES).join(', ')}`)
  }
  return r
}

// The axes a route champions, derived from CHAMPIONS so the two can never disagree.
export function bestFor(name) {
  return Object.entries(CHAMPIONS.axes).filter(([, r]) => r === name).map(([axis]) => axis)
}

// What `studio-gen models --json` prints: every route, what it accepts, and what it's best at.
// Every video route takes --from/--to (veo on its one model), so `frames` is true for all of them.
export function models() {
  return {
    date: CHAMPIONS.date,
    source: CHAMPIONS.source,
    routes: Object.entries(ROUTES).map(([name, r]) => ({
      name,
      kind: r.kind,
      provider: r.provider,
      ...(r.kind === 'video' ? { seconds: r.seconds, ratios: r.ratios, frames: true } : {}),
      bestFor: bestFor(name),
    })),
  }
}
