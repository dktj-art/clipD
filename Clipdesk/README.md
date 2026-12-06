# Clipdesk 2.0

A desktop clipping studio for English and Hindi footage, designed for local AI on a Mac. Import authorised YouTube footage or an MP4, review suggested moments, render captioned clips, prepare post copy, and track campaign work.

## Delivery status

Standalone Apple Silicon and Intel DMGs are now available in the [Mac release](https://github.com/dktj-art/clipD/releases/tag/build-06d4ca4b58dd). Both passed packaged-app startup, API, caption rendering, playback and deletion checks. On 5 December 2026, the Apple Silicon packaged app also passed actual model downloads, Whisper transcription, Qwen clip/copy generation, visual context and captioned AI export. The Apple Silicon build was tested on macOS 26; use macOS 26 or later. The Intel build was tested on macOS 15. See [VERIFICATION.md](VERIFICATION.md) for scope and remaining account-level checks.

The models are pretrained Qwen3.5-4B Q4, its Q8 visual projector, and Whisper large-v3-turbo Q8. They have not received custom fine-tuning. The application supplies campaign instructions and validates AI timestamps. Editorial scores are the model’s judgments and do not predict views or income.

## Desktop installation

1. Download the DMG matching your computer. Apple Silicon Macs use `arm64`. Intel Macs use `x86_64`.
2. Open the DMG and drag Clipdesk into Applications.
3. Open Clipdesk. Under **AI & connections**, download the models, or choose **Import model packs** and select all four offline model ZIPs together.
4. Import footage, choose English, Hindi or auto-detect, and select Local AI analysis.
5. Review the suggestions, adjust the cut and caption style, then render your MP4.

The app starts its service and engines automatically. Models require approximately 4.3 GB, plus working space for source footage and exports. AI, rendering, and scheduled uploads require the app to stay open. The scheduler uses India Standard Time.

The free build uses ad-hoc signing and has not been Apple-notarized. macOS may require approval in Privacy & Security on the first launch. A paid Apple Developer identity is optional for a signed, notarized distribution.

## Build the DMG on GitHub

Keep the app inside `Clipdesk/` and workflows at repository-root `.github/workflows/`. In GitHub Actions, run **Build Clipdesk for Mac**. It compiles the AI engines, bundles Python, fonts and FFmpeg with subtitle support, then tests the packaged application. Passing builds produce verified DMGs and upload them, checksums and dependency sources to a draft release. Review both architecture results before publishing.

The workflows use standard runners in this public repository and upload files directly to Releases, avoiding Actions artifact storage. They create drafts, which require release review before publication. Model files remain separate to keep the app download manageable and each release asset below GitHub’s size limit.

For a Mac developer, run `cd Clipdesk` first; `bash scripts/build-macos.sh` runs the same build locally. Building requires Homebrew, Python 3.12 and the Xcode command-line tools. These are build dependencies. The generated application bundles its runtime dependencies for end users.

## Offline model files

[Download the four offline model ZIPs](https://github.com/dktj-art/clipD/releases/tag/models-45dce0e1f57b). They contain exact upstream weights listed in `models.json`, with pinned revisions, byte counts and SHA-256 digests. Use **Import model packs** in the desktop app and select all four ZIP files together. Clipdesk reads the files directly and verifies them. You can also extract all packs into one folder, preserving the `models` subfolder, and select that subfolder with **Import folder**.

The main Qwen file may be split into `.part1` and `.part2` to fit release-asset limits. Clipdesk joins and verifies those pieces automatically during import. Whisper and the visual projector are complete files. Installation rejects an unexpected checksum. No training is performed during installation.

## Screens and features

- Overview with project, export, scheduled-post and campaign counts.
- MP4 and YouTube import, language selection and optional SRT import.
- AI recommendations using timed transcripts, with optional sampled-frame descriptions when the visual projector is installed. Frame descriptions provide context and do not re-rank candidates.
- A separate preview-analysis mode available before AI installation.
- Clip editor with cut points, titles, descriptions, keywords, framing, captions and logo settings.
- Twelve static caption styles and eight framing layouts. Caption animations and tracked speaker reframing are outside this build.
- Clip preview, downloads, post-copy editing, guarded deletion and failed-task retries.
- Campaign briefs, hashtags, rate/currency, deadlines and progress references.
- Publishing queue with simulation and live adapters for Instagram, YouTube and Facebook Pages.
- Editable result records, including views, submission status and received payment in INR.
- Encrypted connection settings. On macOS the encryption key is kept in Keychain.
- Custom API configuration slots for future adapters. A saved endpoint alone does not implement its service.
- Authenticated REST endpoints and a bundled API explorer for automation.

## Connections

Open **AI & connections** to enter credentials. Secret fields are masked. Leaving an existing secret blank keeps its value. Removing a connection clears its saved credentials. A configured connection has not necessarily been verified by the platform.

YouTube uses a Google OAuth client ID, client secret and refresh token with the video-upload scope. Set upload privacy and the made-for-kids value explicitly. Start with a private test upload.

Instagram uses the existing Facebook Login Graph API adapter, an Instagram professional account ID, access token and a supported Graph API version. Use an account linked and authorised for that API route.

Facebook uses a Page ID, Page access token and a supported Graph API version. The adapter uploads to Facebook Page Reels.

Account permissions, app review, token expiry and platform limits can affect publishing. A post marked **Verify** may have reached the platform. Check the account before creating another upload. Live account tests have not been performed in this delivery.

## n8n

Import `automation/n8n-clipdesk.json`. Create an HTTP Header Auth credential with header `Authorization` and value `Bearer YOUR_TOKEN`, then select it on each HTTP Request node. Reveal the token in Clipdesk’s Automation API screen. Set the authorised video URL in the workflow’s Project settings node.

The workflow passed all 13 nodes in an isolated n8n 2.50.7 test on 6 December 2026 using synthetic footage and preview analysis, including the final binary MP4 download. Actual AI processing was independently tested in the packaged Apple Silicon app.

The example imports one source, polls analysis, renders the first suggestion, polls rendering and downloads the MP4. It uses preview-independent AI processing, so install the models first. It stops on a failed job or timeout and does not schedule live publication.

The API listens on `127.0.0.1:8765` while Clipdesk is open. Run n8n natively on the same Mac for this address to work. A Docker or remote n8n setup needs separate network configuration. The app deliberately binds to loopback. No hosted relay or MCP server is included in this release.

The OpenAPI schema is at `/openapi.json`, and the authenticated explorer is at `/docs`. Mutating operations use the same API as the UI.

## Existing data

Back up an existing data directory while Clipdesk is stopped. Copy its contents into `~/Library/Application Support/Clipdesk` before opening the new desktop app, or configure `CLIPDESK_DATA` for a development launch. Existing records retain their IDs. The source package excludes personal footage, databases, secrets and API tokens.

## Development and verification

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

A development launch prints its authenticated local URL. Open that URL to establish a session. Install FFmpeg and ffprobe for media processing. The Mac build handles AI engine compilation and bundling.

```sh
python -m pip install httpx
python tests/test_workflow.py
```

Tests use an isolated temporary database and synthetic media. The test covers authentication, campaign association, English/Hindi SRT input, vertical blur rendering, byte-range video access, secret masking, scheduling guards, deletion and history retention.

## Sources

- [Qwen3.5 model](https://huggingface.co/Qwen/Qwen3.5-4B)
- [Pinned GGUF distribution](https://huggingface.co/ggml-org/Qwen3.5-4B-GGUF)
- [Whisper](https://github.com/openai/whisper)
- [llama.cpp](https://github.com/ggml-org/llama.cpp)
- [whisper.cpp](https://github.com/ggml-org/whisper.cpp)
- [GitHub release limits](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)
