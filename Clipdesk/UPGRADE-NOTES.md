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

## Results sync, publishing deletion and Analytics graphs

Automatic results sync runs hourly per posted live entry while the app is open, with a manual Sync results button. New posts retain platform media IDs. Older Instagram entries can resolve their permalink against the connected account’s latest 100 media objects. Instagram maps views/likes/comments/shares/saved; YouTube maps viewCount/likeCount/commentCount; Facebook Reels maps blue_reels_play_count (starts excluding replays). Missing or unavailable metrics stay unknown or retain their prior value. Payment and campaign-submission status remain manual. API errors preserve records and indicate token/permission issues. Actual account sync is not yet live-tested. Instagram requires insights permissions; YouTube may need a read-capable OAuth grant.

A typed DELETE confirmation requests permanent live-post deletion through the connected account, then removes the row from the active queue only on platform confirmation. Historic metrics and source clips are retained. Uncertain deletion remains visible as verify_delete, including after app restart. The user can resolve it after checking the live platform. Instagram Facebook Login deletion requires instagram_manage_contents; YouTube deletion needs a delete-capable OAuth scope. No real social posts were deleted during tests.

Ready to post now focuses on unqueued/unpublished exports, with review/approval/scheduling controls. Clip library remains the full file collection. Analytics adds per-post cumulative view lines (last 200 observed snapshots per series, top 5), top-post rankings, and average current views by posting hour in IST. Posting-hour comparisons are descriptive, not causal recommendations; post age and platform view definitions differ.

Tests: mocked platform metric/deletion responses, unknown values, preserved payout/history, permission failures, delete confirmation and recovery, simulated-post protection, dashboard renderers and existing authenticated render workflow. Native build and end-user visual/account checks remain required.

## Facebook publishing diagnostics

Added a read-only Page-token identity check in AI & connections. HTTP/Meta error messages now retain a status/code/subcode and failing publishing stage with known token/secret values redacted. Facebook validates start/transfer/finish responses and waits for publishing confirmation; accepted-but-unconfirmed requests remain Verify to prevent automatic duplicate retries. This does not establish that an existing token has pages_manage_posts, pages_read_engagement and pages_show_list or that its app user has the Page CREATE_CONTENT task. New exports use stereo 48 kHz AAC at 192 kbps and a 2-second GOP at 30 fps. Existing exports are unchanged. Tests use mocked Facebook responses and exercise token mismatch, redaction and confirmed publishing. Live account diagnosis still requires the Page check or a new verified error from the installed update.

## Growth & Monetisation and Trend Autopilot

Two new dark dashboard routes: Growth & monetisation and Trend Autopilot. Reuse existing encrypted account connections. Read-only profile sync fetches available account names, bios and follower/subscriber counts; read permission errors retain the last successful values. Platform eligibility is explicitly user-confirmed, never inferred as approval. Manual country-count imports identify measure, platform and reporting period. Profile wording and weekly action prompts use your niche/language and recorded live-post results. Target countries guide experiments; they do not change account location or guarantee CPM.

Discovery uses up to ten YouTube channel RSS feeds or Google News topic searches without a paid search key. Manual scan or opt-in hourly scanning while the Mac/app are running; bounded feeds, no redirects, deduplicated inbox (maximum 500 items). Only recent items (seven days at discovery) are included; this is not proof of virality. Optional authenticated YouTube video-stat checks record actual view counts and durations, with read-permission errors shown. A known video at or below three minutes cannot become a long-format source project.

Each candidate holds a source link, permission category, evidence, optional campaign and authorised direct MP4 URL. Create clip requires evidence and a source file, deduplicates project creation and enforces a configurable daily project limit. It sends the MP4 through existing local AI transcription, selection and auto-rendering, preserving source and permission evidence. Ready to post remains the approval step; the user schedules each platform. There is no unattended publication from discovery in this version. Existing YouTube URL import behaviour is unchanged; this discovery flow requires the authorised source MP4.

Original concepts use the local text model and headline as unverified research data. Saved concepts identify facts to verify; they are not factual scripts, fact-checked reports or automatically produced original videos. Full long-form video analysis occurs only after authorised footage is imported. Topic RSS headlines alone are not sufficient factual evidence for auto-publication.

Limits: geography import and monetisation status confirmation are manual; no automated programme enrolment, account "boost", trend search across the entire internet, guaranteed earnings, model training, original visual/voice production or automatic rights verification. Profile updates are suggested, never applied remotely. External feed availability, platform API scopes and local model availability affect features. Native bundled smoke checks now require the new API and navigation. Local API/renderer tests use fixtures/mocks; live feed and account access need end-user verification. The installer must finish GitHub's native build checks before distribution.
