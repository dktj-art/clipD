#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ "$(uname -s)" != Darwin ]]; then
  echo 'This build requires macOS.' >&2
  exit 1
fi
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt pyinstaller pillow
brew install cmake ninja ffmpeg-full
export PATH="$(brew --prefix ffmpeg-full)/bin:$PATH"
ffmpeg -hide_banner -filters > /tmp/clipdesk-ffmpeg-filters.txt
if ! grep -q ' subtitles ' /tmp/clipdesk-ffmpeg-filters.txt; then
  echo 'FFmpeg is missing the subtitle renderer.' >&2
  exit 1
fi
mkdir -p build/engines bundle/bin
if [[ ! -d build/engines/llama.cpp ]]; then
  git clone --depth 1 --branch v1.1.0 https://github.com/ggml-org/llama.cpp.git build/engines/llama.cpp
fi
if [[ ! -d build/engines/whisper.cpp ]]; then
  git clone --depth 1 --branch v1.9.6 https://github.com/ggml-org/whisper.cpp.git build/engines/whisper.cpp
fi
cmake -S build/engines/llama.cpp -B build/engines/llama-build -G Ninja -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF -DGGML_METAL_EMBED_LIBRARY=ON -DLLAMA_CURL=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_SERVER=ON
cmake --build build/engines/llama-build --target llama-server -j 3
cmake -S build/engines/whisper.cpp -B build/engines/whisper-build -G Ninja -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF -DGGML_METAL_EMBED_LIBRARY=ON -DWHISPER_BUILD_TESTS=OFF
cmake --build build/engines/whisper-build --target whisper-cli -j 3
cp build/engines/llama-build/bin/llama-server bundle/bin/
cp build/engines/whisper-build/bin/whisper-cli bundle/bin/
python scripts/make-icon.py
python scripts/collect-build-sources.py
python -m PyInstaller --noconfirm --clean --windowed --name Clipdesk \
  --osx-bundle-identifier studio.clipdesk.desktop --icon assets/Clipdesk.icns \
  --add-data 'static:static' --add-data 'assets:assets' --add-data 'models.json:.' \
  --add-data 'THIRD_PARTY.md:.' --add-data 'README.md:.' --add-data 'licenses:licenses' \
  --add-binary 'bundle/bin/llama-server:bundle/bin' \
  --add-binary 'bundle/bin/whisper-cli:bundle/bin' \
  --add-binary "$(command -v ffmpeg):bundle/bin" \
  --add-binary "$(command -v ffprobe):bundle/bin" \
  --collect-all webview --collect-all yt_dlp --collect-all keyring \
  --hidden-import uvicorn.logging --hidden-import uvicorn.loops.auto \
  --hidden-import uvicorn.protocols.http.auto --hidden-import uvicorn.lifespan.on desktop.py
python scripts/smoke-bundle.py dist/Clipdesk.app
mkdir -p build/dmg
cp -R dist/Clipdesk.app build/dmg/
ln -sfn /Applications build/dmg/Applications
# DiskImages can briefly report Resource busy after native application tests.
for attempt in 1 2 3 4 5; do
  if hdiutil create -volname Clipdesk -srcfolder build/dmg -ov -format UDZO "dist/Clipdesk-2.0-$(uname -m).dmg"; then
    break
  fi
  if [ "$attempt" -eq 5 ]; then
    echo "Disk image creation failed after five attempts" >&2
    exit 1
  fi
  sleep 3
done
hdiutil verify "dist/Clipdesk-2.0-$(uname -m).dmg"
shasum -a 256 dist/*.dmg > dist/SHA256SUMS.txt



