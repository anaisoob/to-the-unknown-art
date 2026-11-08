#!/usr/bin/env bash
# Build a self-contained Linux x86_64 tarball of Unknown Horizons:
# a relocatable CPython 3.13 (python-build-standalone via uv), the runtime
# dependencies, the FIFE build from development/build_fife.sh and the game
# with compiled translations and atlases.
#
#   development/package_linux.sh        ->  dist/unknown-horizons-<version>-linux-x86_64.tar.gz
#
# Unpack anywhere and run ./unknown-horizons. Needs only what every desktop
# Linux has (glibc >= the build machine's, libGL, X11 or Wayland, ALSA/Pulse).
set -euo pipefail

UH_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FIFE_DIR="${FIFE_DIR:-$UH_DIR/external/fifengine}"
FIFE_OUT="$FIFE_DIR/out"
PY_VERSION=3.13

cd "$UH_DIR"
VERSION="$(git describe --tags --always --dirty 2>/dev/null || echo unknown)"
NAME="unknown-horizons-$VERSION-linux-x86_64"
DIST="$UH_DIR/dist"
STAGE="$DIST/$NAME"

step() { printf '\n==> %s\n' "$*"; }

FIFE_PKG="$(find "$FIFE_OUT/install" -path '*/site-packages/fife' -type d -print -quit 2>/dev/null)"
[ -n "$FIFE_PKG" ] || { echo "No FIFE install found, run development/build_fife.sh first" >&2; exit 1; }

step "Generated content (translations, atlases)"
if [ ! -f content/atlas.sql ] || [ ! -d content/lang ]; then
	uv run python setup.py build_i18n
fi

# keep only the newest package in dist/ (a game unpacked there from an older
# package is deleted too)
rm -rf "$DIST"/unknown-horizons-*-linux-x86_64 "$DIST"/unknown-horizons-*-linux-x86_64.tar.gz
mkdir -p "$STAGE/lib"

step "Relocatable Python $PY_VERSION"
uv python install "$PY_VERSION" >/dev/null
PY_HOME="$(dirname "$(dirname "$(readlink -f "$(uv python find --managed-python "$PY_VERSION")")")")"
cp -a "$PY_HOME" "$STAGE/python"
PY="$STAGE/python/bin/python$PY_VERSION"
rm -f "$STAGE/python/lib/python$PY_VERSION/EXTERNALLY-MANAGED"
SITE="$("$PY" -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')"

step "Runtime dependencies"
uv export --quiet --frozen --no-default-groups --no-hashes --no-emit-project > "$DIST/requirements.txt"
uv pip install --quiet --python "$PY" -r "$DIST/requirements.txt"
rm "$DIST/requirements.txt"

step "FIFE"
cp -a "$FIFE_PKG" "$SITE/"
cp -a "$FIFE_OUT"/install/lib/libfifengine.so* "$STAGE/lib/"
find "$FIFE_OUT/fife-dependencies/install/lib" -maxdepth 1 -name 'libfifechan*.so*' -exec cp -a {} "$STAGE/lib/" \;

step "Licenses"
LIC="$STAGE/licenses"
FIFECHAN_SRC="$FIFE_OUT/fife-dependencies/extracted/src/fifechan"
mkdir -p "$LIC/fifengine" "$LIC/fifechan" "$LIC/libraries"
cp "$FIFE_DIR/LICENSE.md" "$LIC/fifengine/"
[ -f "$FIFE_DIR/FORK.md" ] && cp "$FIFE_DIR/FORK.md" "$LIC/fifengine/"
cp -r "$UH_DIR/development/fife-patches" "$LIC/fifengine/patches"
cp "$FIFECHAN_SRC/LICENSE.md" "$LIC/fifechan/"
# libraries built by vcpkg and linked into FIFE (build tools and header-only test deps left out)
for dir in "$FIFE_DIR"/vcpkg_installed/x64-linux/share/*/; do
	name="$(basename "$dir")"
	case "$name" in vcpkg-*|catch2) continue ;; esac
	if [ -f "$dir/copyright" ]; then
		mkdir -p "$LIC/libraries/$name"
		cp "$dir/copyright" "$LIC/libraries/$name/"
	fi
done
FIFE_COMMIT="$(git -C "$FIFE_DIR" rev-parse HEAD)"
FIFE_BASE="$(cat "$UH_DIR/development/fife-patches/BASE")"
FIFECHAN_COMMIT="$(git -C "$FIFECHAN_SRC" rev-parse HEAD 2>/dev/null || echo unknown)"
cat > "$LIC/README.md" <<EOF
# Licenses of this package

**The game** (code: GPL-2.0-or-later; art, music, sounds and fonts: see
\`doc/LICENSE\` and \`doc/licenses/\`) is a fork of Unknown Horizons,
https://github.com/unknown-horizons/unknown-horizons. Its source code is in the
repository this package was built from (version $VERSION).

**fifengine** (LGPL-2.1-or-later, \`fifengine/LICENSE.md\`), the game engine in
\`python/lib/python$PY_VERSION/site-packages/fife\` and \`lib/libfifengine.so*\`,
is modified: it is fifengine (https://github.com/fifengine/fifengine) at commit
$FIFE_BASE plus the patches in \`fifengine/patches/\`, described in
\`fifengine/FORK.md\` (resulting commit $FIFE_COMMIT). You may replace
\`lib/libfifengine.so*\` with your own build of it.

**fifechan** (LGPL-2.1-or-later, \`fifechan/LICENSE.md\`), the GUI library in
\`lib/libfifechan*.so*\`, unmodified: https://github.com/fifengine/fifechan at
commit $FIFECHAN_COMMIT.

**Libraries linked into fifengine** (SDL3, SDL3_image, SDL3_ttf, OpenAL Soft,
FreeType, libpng, zlib, Ogg/Vorbis, GLEW, TinyXML-2, spdlog, ...): their
licenses are in \`libraries/<name>/copyright\`.

**Python** $PY_VERSION (python-build-standalone): \`python/lib/python$PY_VERSION/LICENSE.txt\`;
the Python packages in \`site-packages\` carry their licenses in their
\`*.dist-info\` folders.
EOF

step "Game files"
# tracked files of the game itself plus the generated content .gitignore hides
git ls-files -z -- horizons content run_uh.py README.md doc | tar --null -T - -cf - | tar -xf - -C "$STAGE"
tar -cf - content/lang content/atlas.sql content/actionsets.json content/tilesets.json content/gfx/atlas \
	| tar -xf - -C "$STAGE"
git describe --tags --always > "$STAGE/content/packages/gitversion.txt" 2>/dev/null || true

cat > "$STAGE/unknown-horizons" <<'EOF'
#!/bin/sh
# Unknown Horizons launcher (self-contained build)
HERE="$(cd "$(dirname "$0")" && pwd)"
export LD_LIBRARY_PATH="$HERE/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
unset PYTHONHOME PYTHONPATH
exec "$HERE/python/bin/python3" -s "$HERE/run_uh.py" "$@"
EOF
chmod +x "$STAGE/unknown-horizons"

step "Smoke check"
LD_LIBRARY_PATH="$STAGE/lib" "$PY" -s -c "from fife import fife; print('FIFE', fife.get_major(), fife.get_minor(), fife.get_patch())"

step "Archive"
tar -C "$DIST" -czf "$DIST/$NAME.tar.gz" "$NAME"
du -h "$DIST/$NAME.tar.gz"
echo "Unpack and run: ./$NAME/unknown-horizons"
