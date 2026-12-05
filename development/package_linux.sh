#!/usr/bin/env bash
# Build a self-contained Linux x86_64 tarball of To The Unknown (a fork of
# Unknown Horizons): a relocatable CPython 3.13 (python-build-standalone via uv),
# the runtime dependencies, the FIFE build from development/build_fife.sh and
# the game with compiled translations and atlases.
#
#   development/package_linux.sh  ->  dist/to-the-unknown-<version>-linux-x86_64.tar.gz
#                                     dist/to-the-unknown-<version>-engine-source.tar.gz
#
# The second archive is the source code of the (L)GPL libraries in the package
# (fifengine with our patches, fifechan, OpenAL Soft, alsa-lib); publish it next
# to the package. The source of the game itself is the git tag of the version.
#
# <version> is the release tag (v0.1.0 -> 0.1.0), otherwise e.g. 0.1.0-3-gabc1234
# or the commit; -dirty means uncommitted changes (never publish such a package).
#
# Unpack anywhere and run ./to-the-unknown. Needs only what every desktop
# Linux has (glibc >= the build machine's, libGL, X11 or Wayland, ALSA/Pulse).
set -euo pipefail

UH_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FIFE_DIR="${FIFE_DIR:-$UH_DIR/external/fifengine}"
FIFE_OUT="$FIFE_DIR/out"
VCPKG_ROOT="${VCPKG_ROOT:-$UH_DIR/external/vcpkg}"
PY_VERSION=3.13
REPO_URL="https://github.com/anaisoob/to-the-unknown"
FIFE_FORK_URL="https://github.com/anaisoob/fifengine"

cd "$UH_DIR"
# no release tag yet: the short commit (upstream tags like 2019.1 are not ours)
VERSION="$(git describe --tags --match 'v[0-9]*.[0-9]*.[0-9]*' --always --dirty 2>/dev/null || echo unknown)"
VERSION="${VERSION#v}"
NAME="to-the-unknown-$VERSION-linux-x86_64"
SRC_NAME="to-the-unknown-$VERSION-engine-source"
DIST="$UH_DIR/dist"
STAGE="$DIST/$NAME"

step() { printf '\n==> %s\n' "$*"; }

FIFE_PKG="$(find "$FIFE_OUT/install" -path '*/site-packages/fife' -type d -print -quit 2>/dev/null)"
[ -n "$FIFE_PKG" ] || { echo "No FIFE install found, run development/build_fife.sh first" >&2; exit 1; }

step "Generated content (translations, atlases)"
# always: release builds draw from the atlases, stale ones would show old graphics;
# compiled translations from scratch, so no file of an old name is left in them
rm -rf content/lang
uv run python setup.py build_i18n

# keep only the newest package in dist/ (a game unpacked there from an older
# package is deleted too)
rm -rf "$DIST"/unknown-horizons-*-linux-x86_64 "$DIST"/unknown-horizons-*-linux-x86_64.tar.gz \
	"$DIST"/to-the-unknown-*-linux-x86_64 "$DIST"/to-the-unknown-*-linux-x86_64.tar.gz \
	"$DIST"/to-the-unknown-*-engine-source.tar.gz
mkdir -p "$STAGE/lib"
# starter that picks a build from dist/<branch>/ (see the script)
install -m 755 "$UH_DIR/development/run_ttu.sh" "$DIST/run_ttu"

step "Relocatable Python $PY_VERSION"
uv python install "$PY_VERSION" >/dev/null
PY_HOME="$(dirname "$(dirname "$(readlink -f "$(uv python find --managed-python "$PY_VERSION")")")")"
cp -a "$PY_HOME" "$STAGE/python"
PY="$STAGE/python/bin/python$PY_VERSION"
rm -f "$STAGE/python/lib/python$PY_VERSION/EXTERNALLY-MANAGED"
SITE="$("$PY" -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')"
# start from an empty site-packages: the shared uv Python may carry packages
# installed into it for development (pytest, coverage, ...)
find "$SITE" -mindepth 1 -maxdepth 1 ! -name README.txt -exec rm -rf {} +

step "Runtime dependencies"
uv export --quiet --frozen --no-default-groups --no-hashes --no-emit-project > "$DIST/requirements.txt"
uv pip install --quiet --python "$PY" -r "$DIST/requirements.txt"
rm "$DIST/requirements.txt"

step "pyenet (multiplayer)"
PYENET_WHEEL="$(ls "$UH_DIR"/external/pyenet/dist/enet-*.whl 2>/dev/null | head -1 || true)"
if [ -z "$PYENET_WHEEL" ]; then
	echo "no pyenet wheel in external/pyenet/dist, run development/build_pyenet.sh" >&2
	exit 1
fi
uv pip install --quiet --python "$PY" "$PYENET_WHEEL"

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
mkdir -p "$LIC/pyenet" "$LIC/enet"
cp "$UH_DIR/external/pyenet/src/LICENSE" "$LIC/pyenet/"
cp "$UH_DIR/external/pyenet/src/enet/LICENSE" "$LIC/enet/"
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

**The game**, To The Unknown $VERSION (code: GPL-2.0-or-later; art, music,
sounds and fonts: see \`doc/LICENSE\` and \`doc/licenses/\`), is a fork of
Unknown Horizons, https://github.com/unknown-horizons/unknown-horizons, and not
affiliated with it. Its source code: $REPO_URL (tag v$VERSION, or the
"Source code" archives of that release).

The source code of the (L)GPL libraries below is in
\`$SRC_NAME.tar.gz\`, published next to this package on
$REPO_URL/releases.

**fifengine** (LGPL-2.1-or-later, \`fifengine/LICENSE.md\`), the game engine in
\`python/lib/python$PY_VERSION/site-packages/fife\` and \`lib/libfifengine.so*\`,
is modified: it is fifengine (https://github.com/fifengine/fifengine) at commit
$FIFE_BASE plus the patches in \`fifengine/patches/\`, described in
\`fifengine/FORK.md\` (resulting commit $FIFE_COMMIT, also at
$FIFE_FORK_URL, branch to-the-unknown). You may replace
\`lib/libfifengine.so*\` with your own build of it.

**fifechan** (LGPL-2.1-or-later, \`fifechan/LICENSE.md\`), the GUI library in
\`lib/libfifechan*.so*\`, modified: https://github.com/fifengine/fifechan at
commit $FIFECHAN_COMMIT plus \`fifengine/patches/0013-*\` (the fifechan patch in
it is \`CMake/patches/fifechan-textfield-caret.patch\` of the fifengine fork:
a visible, blinking text field caret). Its patched source is in the engine
source archive.

**Libraries linked into fifengine** (SDL3, SDL3_image, SDL3_ttf, OpenAL Soft,
FreeType, libpng, zlib, Ogg/Vorbis, GLEW, TinyXML-2, spdlog, ...): their
licenses are in \`libraries/<name>/copyright\`. OpenAL Soft (LGPL-2.0-or-later)
and alsa-lib (LGPL-2.1-or-later) are linked statically into libfifengine; their
sources and the vcpkg build recipes are in the engine source archive, so
libfifengine can be rebuilt with modified versions of them.

**pyenet** (BSD-3-Clause, \`pyenet/LICENSE\`) and **enet** 1.3.18 (MIT,
\`enet/LICENSE\`), the network library of multiplayer games, built into the
Python module \`enet\` in \`site-packages\`: https://github.com/aresch/pyenet and
https://github.com/lsalzman/enet, unmodified (\`development/build_pyenet.sh\`).

**Python** $PY_VERSION (python-build-standalone): \`python/lib/python$PY_VERSION/LICENSE.txt\`;
the Python packages in \`site-packages\` carry their licenses in their
\`*.dist-info\` folders.
EOF

step "Game files"
# tracked files of the game itself plus the generated content .gitignore hides
git ls-files -z -- horizons content run_ttu.py run_server.py README.md CHANGELOG.md doc | tar --null -T - -cf - | tar -xf - -C "$STAGE"
tar -cf - content/lang content/atlas.sql content/actionsets.json content/tilesets.json content/gfx/atlas \
	| tar -xf - -C "$STAGE"
echo "$VERSION" > "$STAGE/content/packages/gitversion.txt"

cat > "$STAGE/to-the-unknown" <<'EOF'
#!/bin/sh
# To The Unknown launcher (self-contained build)
HERE="$(cd "$(dirname "$0")" && pwd)"
export LD_LIBRARY_PATH="$HERE/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
unset PYTHONHOME PYTHONPATH
exec "$HERE/python/bin/python3" -s "$HERE/run_ttu.py" "$@"
EOF
chmod +x "$STAGE/to-the-unknown"

step "Smoke check"
LD_LIBRARY_PATH="$STAGE/lib" "$PY" -s -c "from fife import fife; print('FIFE', fife.get_major(), fife.get_minor(), fife.get_patch())"
"$PY" -s -c "import enet; print('enet', enet.__file__)"

step "Archive"
tar -C "$DIST" -czf "$DIST/$NAME.tar.gz" "$NAME"
du -h "$DIST/$NAME.tar.gz"

step "Engine source archive"
SRC_STAGE="$(mktemp -d)"
trap 'rm -rf "$SRC_STAGE"' EXIT
SRC="$SRC_STAGE/$SRC_NAME"
mkdir -p "$SRC/fifengine" "$SRC/fifechan" "$SRC/vcpkg-ports"
# tracked files of the working trees the package was built from
copy_tracked() {
	git -C "$1" ls-files -z | (cd "$1" && tar --null -T - -cf -) | tar -xf - -C "$2"
}
copy_tracked "$FIFE_DIR" "$SRC/fifengine"
copy_tracked "$FIFECHAN_SRC" "$SRC/fifechan"
cp -r "$UH_DIR/development/fife-patches" "$SRC/fifengine-patches"
cp "$UH_DIR/development/build_fife.sh" "$SRC/"
for port in openal-soft alsa; do
	cp -r "$VCPKG_ROOT/ports/$port" "$SRC/vcpkg-ports/"
done
cp "$VCPKG_ROOT"/downloads/kcat-openal-soft-*.tar.gz "$VCPKG_ROOT"/downloads/alsa-project-alsa-lib-*.tar.gz "$SRC/"
cat > "$SRC/README.md" <<EOF
# Source code of the (L)GPL libraries in To The Unknown $VERSION

Corresponding source for the Linux package \`$NAME.tar.gz\`
($REPO_URL/releases). The game's own source code is the tag v$VERSION of
$REPO_URL.

- \`fifengine/\`: fifengine as built (upstream commit $FIFE_BASE plus our
  patches, commit $FIFE_COMMIT; the patches alone are in \`fifengine-patches/\`).
- \`fifechan/\`: fifechan at commit $FIFECHAN_COMMIT with the text field caret patch
  applied (\`fifengine/CMake/patches/fifechan-textfield-caret.patch\`).
- \`kcat-openal-soft-*.tar.gz\`, \`alsa-project-alsa-lib-*.tar.gz\`: OpenAL Soft and
  alsa-lib as downloaded by vcpkg; \`vcpkg-ports/\` holds the patches and build
  recipes vcpkg applied (vcpkg baseline in \`fifengine/vcpkg.json\`).
- \`build_fife.sh\`: the script that builds all of it (vcpkg, fifechan, fifengine).

The other libraries in the package are under permissive licenses (see
\`licenses/\` in the package).
EOF
tar -C "$SRC_STAGE" -czf "$DIST/$SRC_NAME.tar.gz" "$SRC_NAME"
du -h "$DIST/$SRC_NAME.tar.gz"

echo "Unpack and run: ./$NAME/to-the-unknown"
