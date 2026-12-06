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

## Review workflow update

Ready to post combines playback, post copy, deterministic file/ratio/duration/audio/caption checks and saved campaign rules. Approval is a local editorial decision and becomes stale when export metadata or campaign rules change. Campaign rules can specify duration bounds, required hashtags and credit text. Batch review renders selected suggestions in portrait fill.

Editorial accept/reject feedback is stored locally (last 100 entries); recent feedback is included as data in future selection and hook prompts. It can be cleared in AI & connections. No weights change. Hook Lab asks the installed local model for three transcript-grounded title/caption options, validates the response and lets the user apply a chosen option. Tests use a mocked model for hook-response validation; real hook quality still needs end-user evaluation.

Fixed remaining white backgrounds in publishing-account cards and framing labels. Added bounded disk-image creation retries. These source changes need a new native build before they reach the installed Mac app. Live platform analytics/publishing, subject tracking, exact word alignment and automatic update installation remain separate outstanding work.

## Update asset consistency fix

Fresh private browser session on each desktop launch; content-versioned CSS/JavaScript URLs; no-store headers on app UI and API responses; visible content-derived UI build ID. This addresses cached old assets surviving app replacement. Projects, models, database and encrypted credentials remain in Application Support. Added a Ready to post navigation entry and Batch shortcut on ready project rows. Native interactive visual validation remains necessary; tests cover generated HTML, asset headers, thumbnails, render checks and API workflows.
