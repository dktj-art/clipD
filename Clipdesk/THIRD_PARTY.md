# Third-party components

Clipdesk integrates the following independently maintained projects. Preserve their notices when distributing the application. Model manifests pin download revisions and digests.

| Component | Licence / notice | Upstream |
| --- | --- | --- |
| Qwen3.5-4B and visual projector | Apache-2.0 | https://huggingface.co/Qwen/Qwen3.5-4B |
| Whisper model | MIT as distributed by the official Whisper repository | https://github.com/openai/whisper |
| llama.cpp | MIT | https://github.com/ggml-org/llama.cpp |
| whisper.cpp | MIT | https://github.com/ggml-org/whisper.cpp |
| Noto Sans and Noto Sans Devanagari | SIL Open Font License, included with font files | https://github.com/google/fonts |
| pywebview | BSD-3-Clause | https://github.com/r0x0r/pywebview |
| FastAPI | MIT | https://github.com/fastapi/fastapi |
| Uvicorn | BSD-3-Clause | https://github.com/encode/uvicorn |
| yt-dlp | See its bundled distribution licence and dependency notices | https://github.com/yt-dlp/yt-dlp |
| FFmpeg | Build-dependent LGPL/GPL and linked-library notices | https://ffmpeg.org/legal.html |

The macOS build uses Homebrew FFmpeg and its linked libraries. The build produces source archives and package metadata alongside the application artifacts. Redistribute those source artifacts and retained notices with the binary release. PyInstaller gathers native dependencies. Keep its generated dependency report with the build records.

The source distribution and model archives include copies of upstream licence files in `licenses`. The macOS build includes engine licences and creates a package/source manifest for its Homebrew dependencies. No third-party service credentials are included.
