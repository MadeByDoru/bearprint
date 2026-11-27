#!/bin/sh
# Regenerates icon.icns (macOS) and icon.ico (Windows) from bear.svg. macOS only: needs Chrome, sips, iconutil, Pillow.
set -e
cd "$(dirname "$0")"
T=$(mktemp -d)
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu --hide-scrollbars \
  --user-data-dir="$T/chrome" --window-size=1024,1024 --screenshot="$T/icon.png" "file://$PWD/bear.svg" 2>/dev/null
mkdir "$T/icon.iconset"
for s in 16 32 128 256 512; do
  sips -z $s $s "$T/icon.png" --out "$T/icon.iconset/icon_${s}x${s}.png" >/dev/null
  sips -z $((s*2)) $((s*2)) "$T/icon.png" --out "$T/icon.iconset/icon_${s}x${s}@2x.png" >/dev/null
done
iconutil -c icns "$T/icon.iconset" -o icon.icns
"${PYTHON:-python3}" -c "from PIL import Image; Image.open('$T/icon.png').save('icon.ico', sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])"
rm -rf "$T"
echo "icon.icns and icon.ico updated"
