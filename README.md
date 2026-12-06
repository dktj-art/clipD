# Clipdesk 2.0

A local Mac studio for turning English and Hindi footage into captioned clips, post copy and organised campaign work.

## Download and open

| Your Mac | Installer | Tested system |
| --- | --- | --- |
| Apple Silicon, including M5 Pro | [Download Apple Silicon DMG](https://github.com/dktj-art/clipD/releases/download/build-06d4ca4b58dd/Clipdesk-2.0-arm64.dmg) | macOS 26 |
| Intel | [Download Intel DMG](https://github.com/dktj-art/clipD/releases/download/build-06d4ca4b58dd/Clipdesk-2.0-x86_64.dmg) | macOS 15 |

1. Open the DMG and drag **Clipdesk** into **Applications**.
2. Launch Clipdesk. No terminal, Python installation or Homebrew setup is required.
3. In **AI & connections**, download the three pretrained models (about 4.3 GB). Alternatively, download [all four offline model ZIPs](https://github.com/dktj-art/clipD/releases/tag/models-45dce0e1f57b), choose **Import model packs**, and select all four together.
4. Import an authorised MP4 or YouTube source, choose English/Hindi/auto-detect, review suggested cuts and render.

Use macOS 26 or later for this Apple Silicon distribution. This free build is ad-hoc signed, not Apple-notarized; macOS may require first-launch approval in **System Settings > Privacy & Security**.

## Included

- Local Qwen and Whisper AI; suggested clips, titles, descriptions and keywords.
- English/Hindi caption support, 12 static caption styles and 8 framing layouts.
- Clip editor, preview, export, retries and clip deletion that preserves the source video.
- Campaign workspace, publishing queue and result tracking.
- Encrypted Instagram, Facebook and YouTube connection slots, plus custom API configuration.
- Authenticated REST API and an [n8n starter workflow](Clipdesk/automation/n8n-clipdesk.json).

## Verification and setup still needed

Both native Mac builds passed packaged-app startup, API authentication, MP4/SRT import, caption rendering, video playback and deletion. Both DMGs passed disk-image verification. The Apple Silicon packaged app also passed HTTPS model installation with SHA-256 checks, Whisper transcription, Qwen clip selection and post copy, visual context and a captioned AI export.

[Release and checksums](https://github.com/dktj-art/clipD/releases/tag/build-06d4ca4b58dd) · [Build logs](https://github.com/dktj-art/clipD/actions/runs/47314608924) · [Detailed verification](Clipdesk/VERIFICATION.md) · [Full app guide](Clipdesk/README.md)

Live social publishing requires your authorised account credentials and has not been account-tested. A saved custom API slot needs an adapter before it can exchange data. The n8n example requires credentials and testing in your instance. Keep Clipdesk open for processing and scheduled posts.

The models are pretrained; no custom training or fine-tuning was performed. Their quality should be reviewed on your footage. No views, campaign approval or income is guaranteed. Full AI inference passed on the packaged Apple Silicon app. Performance on your own footage and clean-Mac first launch remain end-user checks.

## Source layout

Application source is in `Clipdesk/`; GitHub workflows are in `.github/workflows/`. The Mac workflow builds both architectures and saves passing installers to a draft release. The separate model workflow prepares verified offline packs. Dependency sources and licences accompany the binary release.
