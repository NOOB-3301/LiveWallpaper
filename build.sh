#!/usr/bin/env bash
# Builds build/PaperFlow.app (the settings window) with the background service nested inside it at
#   Contents/Library/LoginItems/PaperFlowService.app
# Both are written in Blood (src/). Needs Blood 0.0.27 and Xcode's command line tools.
# Signed ad hoc, inner bundle first. The version is VERSION in src/core.
#   BUILD_NUMBER=45 ./build.sh   CFBundleVersion (default: the version itself)
set -euo pipefail
cd "$(dirname "$0")"
export PATH="$HOME/.blood/bin:$PATH" MACOSX_DEPLOYMENT_TARGET=15.0

APP="build/PaperFlow.app"
SERVICE="$APP/Contents/Library/LoginItems/PaperFlowService.app"
VERSION="$(sed -n 's/^pub const VERSION: str = "\([0-9.]*\)"$/\1/p' src/core/*.blood)"
[[ -n "$VERSION" ]] || { echo "error: no VERSION in src/core" >&2; exit 1; }

mkdir -p build
(cd src && blood check && blood build pf.app.main -o ../build/PaperFlow && blood build pf.service.main -o ../build/PaperFlowService)

rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources" "$SERVICE/Contents/MacOS"
mv build/PaperFlow "$APP/Contents/MacOS/"
mv build/PaperFlowService "$SERVICE/Contents/MacOS/"
cp Resources/AppIcon.icns "$APP/Contents/Resources/"
cp Resources/Info.plist "$APP/Contents/Info.plist"
cp Resources/Service-Info.plist "$SERVICE/Contents/Info.plist"
for bundle in "$APP" "$SERVICE"; do
  printf 'APPL????' > "$bundle/Contents/PkgInfo"
  plutil -replace CFBundleShortVersionString -string "$VERSION" "$bundle/Contents/Info.plist"
  plutil -replace CFBundleVersion -string "${BUILD_NUMBER:-$VERSION}" "$bundle/Contents/Info.plist"
done

codesign --force --sign - "$SERVICE"
codesign --force --sign - "$APP"
scripts/verify-bundle.sh "$APP" "$VERSION"
echo "Built $APP"
