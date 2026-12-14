#!/bin/zsh
set -e
cd "$(dirname "$0")"
APP=build/MyRug.app

# compile first, so a failed build never leaves an empty app behind
mkdir -p build/tmp
swiftc -O -swift-version 5 Sources/*.swift -o build/tmp/MyRug

rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
mv build/tmp/MyRug "$APP/Contents/MacOS/MyRug"
cp Info.plist "$APP/Contents/Info.plist"
cp Resources/*.jpg "$APP/Contents/Resources/"
codesign --force --sign - "$APP"
echo "Built $APP"
