# Verification record

Linux functional checks completed on 3 December 2026; the integration test passed again on 4 December. Native Intel checks passed on 4 December and Apple Silicon checks, including full packaged AI inference, passed on 5 December 2026. Public installer checksums and isolated n8n execution were verified on 6 December 2026.

| Area | Result |
| --- | --- |
| API authentication and cross-origin/host checks | Passed |
| MP4 and SRT import through the API | Passed |
| Campaign assignment and persistence | Passed |
| Captioned 720 × 1280 MP4 rendering with blur layout | Passed with English and Devanagari subtitle text |
| All 8 framing filters and 12 caption styles | Passed render checks with English/Devanagari text |
| Video byte-range playback | Passed |
| Encrypted credential storage and secret masking | Passed |
| Scheduled-post deletion guards | Passed |
| Clip deletion, source preservation and history retention | Passed |
| Browser navigation, import, review, render and deletion | Passed in Chromium headless |
| Video element persistence during unrelated polling updates | Passed |
| Narrow-screen layout | Passed 390-pixel overflow check and visual inspection |
| Offline model pack import | Passed all three packs, including Qwen reconstruction and SHA-256 verification |
| Qwen clip selection | Passed a small mixed English/Hindi transcript smoke test with validated candidate IDs and durations |
| Qwen Hindi generation | Produced Devanagari output in smoke test |
| Qwen visual input | Described a local app icon and a sampled video frame |
| Whisper speech recognition | Produced timed SRT from the upstream JFK English audio sample |
| Full AI pipeline | MP4 import → Whisper → Qwen clip and copy → sampled-frame description → auto-rendered captioned MP4 passed |

## Native Mac distribution checks — 4–5 December 2026

[Successful build run](https://github.com/dktj-art/clipD/actions/runs/47314608924), source commit `06d4ca4b58dd615c9ed4c2f1545f4bc498ef123a`.

| Check | Apple Silicon / macOS 26 | Intel / macOS 15 |
| --- | --- | --- |
| Compile and bundle llama.cpp and whisper.cpp | Passed | Passed |
| Execute bundled FFmpeg, ffprobe and AI engine binaries | Passed | Passed |
| Start the packaged desktop application and authenticated API | Passed | Passed |
| Import synthetic MP4 and English/Hindi SRT | Passed | Passed |
| Render captioned vertical video with blur framing | Passed | Passed |
| Byte-range playback and clip/source deletion | Passed | Passed |
| Create DMG and validate using hdiutil | Passed | Passed |
| Upload DMG, checksums and dependency sources | Passed | Passed |

[Offline model pack job](https://github.com/dktj-art/clipD/actions/runs/47271697168) downloaded and SHA-256 verified all three pinned models, packaged four ZIPs and uploaded them with checksums and licences. These are unmodified pretrained weights.

The Apple Silicon packaged app additionally installed all three models through its own HTTPS downloader, verified their SHA-256 hashes, transcribed the upstream JFK English speech sample with Whisper, generated a selected cut and post metadata with Qwen, produced visual context, rendered a captioned MP4 and deleted the test records. The Intel package ran the preview/SRT checks above; full AI inference was not repeated on Intel.

Both public DMG downloads were streamed and matched the published checksums on 6 December:

- ARM64: `7aa45ac42dc9ac09653227c63cf8d4efe738db2d4b1dd34ff2712daf80db3052`
- Intel: `bce7d8d23b13fccfd0f808a8b659d522e2a7c34c34e6a44b310ddd2bd39ab882`

[Published installers](https://github.com/dktj-art/clipD/releases/tag/build-06d4ca4b58dd).

## n8n integration — 6 December 2026

Imported the repository starter workflow and an isolated Header Auth credential into n8n 2.50.7. All 13 nodes completed successfully, including authenticated import, status polling, first-clip render, render polling and binary MP4 download (`video/mp4`, approximately 14 kB). Execution state and the final binary were verified from the isolated n8n execution record.

The test used a synthetic 24-second MP4, a test-only media downloader fixture, loopback port 8785, and preview analysis. No social credentials were used. This verifies n8n/API wiring and rendering, not YouTube retrieval or AI processing through n8n; actual AI processing was independently verified in the packaged Mac test.

## Remaining verification

- First launch from a downloaded DMG on a clean end-user Mac, including Gatekeeper approval, native file dialogs and interactive Keychain prompts. CI starts the packaged executable directly.
- Interactive use and performance on the user’s M5 Pro with their own footage.
- Live Instagram, Facebook and YouTube publishing with authorised accounts.
- YouTube source-link import against a real user-authorised source and its current access requirements.
- n8n setup in the user’s own instance, including credentials and any Docker/remote network configuration.
- Broader Hindi/Hinglish transcription accuracy, niche-specific clip quality and performance on the user’s M5 Pro.

These are functional smoke tests. No custom model training, fine-tuning, virality benchmark, or revenue evaluation was performed. Installed model files retain their upstream pretrained weights. Sampled frames add descriptive context; the candidate ranking uses the transcript and campaign brief.
