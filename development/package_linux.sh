#!/usr/bin/env bash
# Build a self-contained Linux x86_64 tarball of Unknown Horizons:
# a relocatable CPython 3.13 (python-build-standalone via uv), the runtime
# dependencies, the FIFE build from development/build_fife.sh and the game
# with compiled translations and atlases.
#
#   development/package_linux.sh        ->  dist/unknown-horizons-<version>-linux-x86_64.tar.gz
#
# Only the tarball goes to dist/; the files are assembled in build/linux-package/.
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
# assemble outside dist/, where the tarball may be unpacked and running
STAGE_ROOT="$UH_DIR/build/linux-package"
STAGE="$STAGE_ROOT/$NAME"

step() { printf '\n==> %s\n' "$*"; }

FIFE_PKG="$(find "$FIFE_OUT/install" -path '*/site-packages/fife' -type d -print -quit 2>/dev/null)"
[ -n "$FIFE_PKG" ] || { echo "No FIFE install found, run development/build_fife.sh first" >&2; exit 1; }

step "Generated content (translations, atlases)"
if [ ! -f content/atlas.sql ] || [ ! -d content/lang ]; then
	uv run python setup.py build_i18n
fi

rm -rf "$STAGE"
mkdir -p "$STAGE/lib" "$DIST"

step "Relocatable Python $PY_VERSION"
uv python install "$PY_VERSION" >/dev/null
PY_HOME="$(dirname "$(dirname "$(readlink -f "$(uv python find --managed-python "$PY_VERSION")")")")"
cp -a "$PY_HOME" "$STAGE/python"
PY="$STAGE/python/bin/python$PY_VERSION"
rm -f "$STAGE/python/lib/python$PY_VERSION/EXTERNALLY-MANAGED"
SITE="$("$PY" -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')"

step "Runtime dependencies"
uv export --quiet --frozen --no-default-groups --no-hashes --no-emit-project > "$STAGE_ROOT/requirements.txt"
uv pip install --quiet --python "$PY" -r "$STAGE_ROOT/requirements.txt"
rm "$STAGE_ROOT/requirements.txt"

step "FIFE"
cp -a "$FIFE_PKG" "$SITE/"
cp -a "$FIFE_OUT"/install/lib/libfifengine.so* "$STAGE/lib/"
find "$FIFE_OUT/fife-dependencies/install/lib" -maxdepth 1 -name 'libfifechan*.so*' -exec cp -a {} "$STAGE/lib/" \;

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
tar -C "$STAGE_ROOT" -czf "$DIST/$NAME.tar.gz" "$NAME"
du -h "$DIST/$NAME.tar.gz"
echo "Unpack and run: ./$NAME/unknown-horizons"
