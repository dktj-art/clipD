# Upgrade work in progress

Implemented locally on 6 December 2026:

- Dark workspace theme and project thumbnails. Clip cards use their source thumbnail until playback.
- Default full-frame portrait crop for new templates and editor exports; adjustable horizontal crop position.
- Transcript-driven phrase-pop captions (approximate phrase timing, not forced word alignment), with a non-animated option and basic colour finish.
- Portrait source preview with timed subtitle overlay. This is an editing aid; rendered typography, phrase timing and effects must be checked in the MP4.
- Analytics derived from manually recorded live publishing outcomes. No automatic platform analytics collection.
- English/Hindi output prompts, Arabic-script response retry/rejection and more specific grounded copy instructions. No model fine-tuning has been performed.
- HTTP CSP, no-sniff, anti-framing and referrer headers.
- Link to releases and instructions to replace the app while retaining the separate data/model directory.

Validation: Python compile, JavaScript syntax, actual FFmpeg render, authenticated API, thumbnail JPEG, security headers and existing workflow/deletion integration tests. Native Mac packaging and visual browser acceptance are still required for this revision. Browser validation was attempted but this environment lacks a runnable Chromium binary and its browser download was denied by the network. Exact rendered preview is now available in the editor and produces a retained library export; it shows actual typography, animation and framing before a final decision. Outcome records now retain dated history and optional engagement counts. Existing published DMGs do not contain these changes.

Remaining: subject tracking, precise word alignment, pixel-matched rendered editor preview, visual browser acceptance, platform analytics sync, update installer verification, native regression and notarized distribution.

Apple notarization requires a valid Developer ID Application certificate and Apple notary credentials. Hardening HTTP responses does not confer Apple approval. Do not disable Gatekeeper or strip quarantine as part of installation. Do not claim malware certification or guaranteed views.
