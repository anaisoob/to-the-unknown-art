#!/bin/bash
# Build the pyenet bindings (Python module "enet", needed for multiplayer) as a wheel
# for the Python the Linux package ships:
#
#   development/build_pyenet.sh   ->  external/pyenet/dist/enet-*.whl
#
# pyenet's sdist on PyPI lacks the enet C sources, so both come from git at fixed
# commits: pyenet (BSD-3-Clause) with enet 1.3.18 (MIT) in its enet/ folder, where
# pyenet's setup.py builds it in statically. development/package_linux.sh installs
# the wheel. For a source checkout: uv pip install external/pyenet/dist/enet-*.whl
set -euo pipefail

UH_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY_VERSION=3.13
PYENET_URL="https://github.com/aresch/pyenet"
PYENET_COMMIT="e2b7544ff7d57fe421bdf4563d958e0fcb496d9f"
ENET_URL="https://github.com/lsalzman/enet"
ENET_TAG="v1.3.18"
ENET_COMMIT="2662c0de09e36f2a2030ccc2c528a3e4c9e8138a"

OUT="$UH_DIR/external/pyenet"
SRC="$OUT/src"

checkout() { # url commit dir [tag]
	if [ ! -d "$3/.git" ]; then
		git clone --quiet ${4:+--branch "$4" --depth 1} "$1" "$3"
	fi
	git -C "$3" fetch --quiet origin "$2" 2>/dev/null || true
	git -C "$3" -c advice.detachedHead=false checkout --quiet "$2"
	test "$(git -C "$3" rev-parse HEAD)" = "$2"
}

mkdir -p "$OUT"
checkout "$PYENET_URL" "$PYENET_COMMIT" "$SRC"
checkout "$ENET_URL" "$ENET_COMMIT" "$SRC/enet" "$ENET_TAG"

uv python install "$PY_VERSION" >/dev/null
PY="$(uv python find --managed-python "$PY_VERSION")"
BUILD_ENV="$OUT/build-env"
rm -rf "$BUILD_ENV" "$OUT/dist"
uv venv --quiet --python "$PY" "$BUILD_ENV"
VIRTUAL_ENV="$BUILD_ENV" uv pip install --quiet cython setuptools wheel
# no build isolation: pyenet's setup.py imports Cython before it declares it
"$BUILD_ENV/bin/python" -m pip --version >/dev/null 2>&1 || VIRTUAL_ENV="$BUILD_ENV" uv pip install --quiet pip
(cd "$SRC" && rm -rf build && "$BUILD_ENV/bin/python" -m pip wheel --quiet --no-build-isolation --no-deps -w "$OUT/dist" .)
rm -rf "$BUILD_ENV"
"$PY" -c "import sys, zipfile, glob; w = glob.glob('$OUT/dist/enet-*.whl'); assert len(w) == 1, w; print(w[0])"
