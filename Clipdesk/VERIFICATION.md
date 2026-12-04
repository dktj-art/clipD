# Verification record

Linux functional checks completed on 3 December 2026; the integration test passed again on 4 December. Native Apple Silicon and Intel packages passed the checks below on GitHub-hosted Mac runners on 4 December 2026.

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

## Native Mac distribution checks — 4 December 2026

[Successful build run](https://github.com/dktj-art/clipD/actions/runs/47271307580), source commit `42a49f4bbc992dc7573010840a52f32c7a0db68a`.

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

The native test uses preview analysis and imported subtitles; it does not load the multi-gigabyte AI models. Earlier full AI pipeline tests were performed on Linux.

## Remaining verification

- First launch from a downloaded DMG on a clean end-user Mac, including Gatekeeper approval, native file dialogs and interactive Keychain prompts. CI starts the packaged executable directly.
- Full native model inference, UI interaction and performance on the user’s M5 Pro.
- Live Instagram, Facebook and YouTube publishing with authorised accounts.
- YouTube source-link import against a real user-authorised source and its current access requirements.
- n8n workflow execution in a user instance. The JSON is provided as a starter and requires Header Auth credentials.
- Broader Hindi/Hinglish transcription accuracy, niche-specific clip quality and performance on the user’s M5 Pro.

These are functional smoke tests. No custom model training, fine-tuning, virality benchmark, or revenue evaluation was performed. Installed model files retain their upstream pretrained weights. Sampled frames add descriptive context; the candidate ranking uses the transcript and campaign brief.
