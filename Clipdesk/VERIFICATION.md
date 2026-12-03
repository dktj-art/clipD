# Verification record

Validated on 3 December 2026 in a Linux x86_64 workspace. Target Mac hardware was unavailable.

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

## Remaining verification

- Build and launch the app on an Apple Silicon Mac, including native dialogs, Keychain and bundled engine loading.
- Run the included DMG workflow and validate the installer on a clean Mac. No DMG has been produced in this workspace.
- Intel Mac build and launch.
- Live Instagram, Facebook and YouTube publishing with authorised accounts.
- YouTube source-link import against a real user-authorised source and its current access requirements.
- n8n workflow execution in a user instance. The JSON is provided as a starter and requires Header Auth credentials.
- Broader Hindi/Hinglish transcription accuracy, niche-specific clip quality and performance on the user’s M5 Pro.

These are functional smoke tests. No custom model training, fine-tuning, virality benchmark, or revenue evaluation was performed. Installed model files retain their upstream pretrained weights. Sampled frames add descriptive context; the candidate ranking uses the transcript and campaign brief.
