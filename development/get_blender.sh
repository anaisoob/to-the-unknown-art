#!/usr/bin/env bash
# Download the portable Blender used by development/render_unit.py into external/
# (no installation, no root). Checks the archive against blender.org's sha256 list.
#
#   development/get_blender.sh          ->  external/blender-<version>-linux-x64/blender
set -euo pipefail

VERSION="${BLENDER_VERSION:-4.5.16}"
SERIES="${VERSION%.*}"
NAME="blender-$VERSION-linux-x64"
URL="https://download.blender.org/release/Blender$SERIES"
EXTERNAL="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/external"

if [ -x "$EXTERNAL/$NAME/blender" ]; then
	echo "$EXTERNAL/$NAME/blender"
	exit 0
fi

mkdir -p "$EXTERNAL"
tmp="$(mktemp -d "$EXTERNAL/.blender-download.XXXXXX")"
trap 'rm -rf "$tmp"' EXIT
curl -fL --progress-bar "$URL/$NAME.tar.xz" -o "$tmp/$NAME.tar.xz"
curl -fsL "$URL/blender-$VERSION.sha256" | grep " $NAME.tar.xz\$" > "$tmp/sha256"
(cd "$tmp" && sha256sum -c sha256)
tar -xf "$tmp/$NAME.tar.xz" -C "$EXTERNAL"
echo "$EXTERNAL/$NAME/blender"
