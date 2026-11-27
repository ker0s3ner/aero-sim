#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "AeroSim requires macOS and AppKit to build its native app." >&2
  exit 1
fi

TARGET_ARCH="${1:-universal2}"
case "$TARGET_ARCH" in
  universal2) ARCHS="arm64;x86_64" ;;
  arm64|x86_64) ARCHS="$TARGET_ARCH" ;;
  *) echo "Usage: $0 [universal2|arm64|x86_64]" >&2; exit 2 ;;
esac

BUILD_DIR="$ROOT_DIR/build/macos-$TARGET_ARCH"
APP_NAME="AeroSim"
if [[ "$TARGET_ARCH" != "universal2" ]]; then
  APP_NAME="AeroSim-$TARGET_ARCH"
fi
mkdir -p "$ROOT_DIR/dist"
cmake -E rm -rf "$ROOT_DIR/dist/$APP_NAME.app"
cmake -E rm -rf "$ROOT_DIR/dist/arm64" "$ROOT_DIR/dist/x86_64"
cmake -E rm -rf "$ROOT_DIR/build/packaging-venv" "$ROOT_DIR/build/packaging-x86_64" "$ROOT_DIR/build/pyinstaller" "$ROOT_DIR/build/AeroSim"
cmake -S "$ROOT_DIR" -B "$BUILD_DIR" \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_OSX_ARCHITECTURES="$ARCHS" \
  -DCMAKE_RUNTIME_OUTPUT_DIRECTORY="$ROOT_DIR/dist" \
  -DAEROSIM_BUNDLE_NAME="$APP_NAME"
cmake --build "$BUILD_DIR" --config Release --parallel
echo "Native macOS app created at: $ROOT_DIR/dist/$APP_NAME.app"
