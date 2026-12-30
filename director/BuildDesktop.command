#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
app="Director Studio 10.app/Contents"
mkdir -p "$app/MacOS"
swiftc -module-cache-path "${SWIFT_MODULECACHE_PATH:-$TMPDIR/director-modules}" -O -parse-as-library Desktop.swift -o "$app/MacOS/DirectorStudio"
cat > "$app/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><dict>
<key>CFBundleIdentifier</key><string>com.editnerdman.director10desktop</string>
<key>CFBundleName</key><string>Director Studio 10</string>
<key>CFBundleExecutable</key><string>DirectorStudio</string>
<key>CFBundleVersion</key><string>10.0.0</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>NSHighResolutionCapable</key><true/>
</dict></plist>
PLIST
codesign --force --sign - "Director Studio 10.app"
