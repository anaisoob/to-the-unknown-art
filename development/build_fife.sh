#!/usr/bin/env bash
# Build fifengine (with Python bindings) under external/, mirroring
# .github/workflows/uh-tests.yml. Afterwards `source development/fife_env.sh`
# makes `from fife import fife` work for run_ttu.py and pytest.
#
# Layout (inside the UH checkout, ignored by git):
#   external/fifengine   fifengine source (cloned if missing), build in out/
#   external/vcpkg       vcpkg (cloned + bootstrapped if missing)
#
# The fifengine we use is upstream at the commit in development/fife-patches/BASE
# plus the patches next to it (see FORK.md in them). A fresh clone gets exactly
# that; FIFE_REPO can point at a published fork instead (then FIFE_REF is used
# as is and no patches are applied).
#
# Environment overrides: FIFE_DIR, VCPKG_ROOT, FIFE_REPO, FIFE_REF (clone only),
# CC/CXX (default clang-19), FIFE_PRESET (default clang18-x64-linux-rel).
set -euo pipefail

UH_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FIFE_DIR="${FIFE_DIR:-$UH_DIR/external/fifengine}"
VCPKG_ROOT="${VCPKG_ROOT:-$UH_DIR/external/vcpkg}"
FIFE_UPSTREAM=https://github.com/fifengine/fifengine
FIFE_REPO="${FIFE_REPO:-$FIFE_UPSTREAM}"
PATCH_DIR="$UH_DIR/development/fife-patches"
FIFE_REF="${FIFE_REF:-local/main}"
FIFE_PRESET="${FIFE_PRESET:-clang18-x64-linux-rel}"
CC="${CC:-clang-19}"
CXX="${CXX:-clang++-19}"
TRIPLET=x64-linux

DEPS_DIR="$FIFE_DIR/out/fife-dependencies"
BUILD_DIR="$FIFE_DIR/out/build/uh"
INSTALL_DIR="$FIFE_DIR/out/install"
VCPKG_INSTALLED_DIR="$FIFE_DIR/vcpkg_installed"

export VCPKG_ROOT VCPKG_DISABLE_METRICS=1 VCPKG_FORCE_SYSTEM_BINARIES=1
export VCPKG_FEATURE_FLAGS=manifests,versions,binarycaching,registries

step() { printf '\n==> %s\n' "$*"; }

if [ ! -d "$FIFE_DIR/.git" ]; then
	if [ "$FIFE_REPO" = "$FIFE_UPSTREAM" ]; then
		base="$(cat "$PATCH_DIR/BASE")"
		step "Cloning fifengine at $base and applying development/fife-patches"
		git clone "$FIFE_REPO" "$FIFE_DIR"
		git -C "$FIFE_DIR" switch -c local/main "$base"
		git -C "$FIFE_DIR" -c user.name="fife-patches" -c user.email="fife-patches@localhost" \
			am "$PATCH_DIR"/*.patch
	else
		step "Cloning fifengine fork $FIFE_REPO ($FIFE_REF)"
		git clone --branch "$FIFE_REF" "$FIFE_REPO" "$FIFE_DIR"
	fi
fi
step "fifengine at $(git -C "$FIFE_DIR" log -1 --format='%h %ad %s' --date=short)"

if [ ! -x "$VCPKG_ROOT/vcpkg" ]; then
	step "Bootstrapping vcpkg in $VCPKG_ROOT"
	[ -d "$VCPKG_ROOT/.git" ] || git clone https://github.com/microsoft/vcpkg "$VCPKG_ROOT"
	"$VCPKG_ROOT/bootstrap-vcpkg.sh" -disableMetrics
fi

# fifengine needs CMake >= 4.3, newer than most distributions ship.
CMAKE_MIN=4.3
cmake_ok() { printf '%s\n%s\n' "$CMAKE_MIN" "$(cmake --version 2>/dev/null | sed -n 's/cmake version //p')" | sort -VC; }
if ! cmake_ok; then
	TOOLS_VENV="$FIFE_DIR/out/tools-venv"
	if [ ! -x "$TOOLS_VENV/bin/cmake" ]; then
		step "Installing CMake >= $CMAKE_MIN into $TOOLS_VENV"
		uv venv -q "$TOOLS_VENV"
		uv pip install -q --python "$TOOLS_VENV/bin/python" "cmake>=$CMAKE_MIN" ninja
	fi
	export PATH="$TOOLS_VENV/bin:$PATH"
fi
step "Using $(cmake --version | head -1), ninja $(ninja --version)"

step "vcpkg install (fifengine manifest)"
(cd "$FIFE_DIR" && "$VCPKG_ROOT/vcpkg" install --triplet "$TRIPLET" --x-install-root="$VCPKG_INSTALLED_DIR")

step "Configure + build non-vcpkg dependencies (fifechan, SWIG)"
cmake -S "$FIFE_DIR/dependencies" -B "$DEPS_DIR/build" -G Ninja \
	-DCMAKE_BUILD_TYPE=Release \
	-DCMAKE_C_COMPILER="$CC" -DCMAKE_CXX_COMPILER="$CXX" \
	-DFIFE_DEPENDENCIES_ROOT="$DEPS_DIR" \
	-DCMAKE_TOOLCHAIN_FILE="$VCPKG_ROOT/scripts/buildsystems/vcpkg.cmake" \
	-DVCPKG_TARGET_TRIPLET="$TRIPLET" \
	-DVCPKG_INSTALLED_DIR="$VCPKG_INSTALLED_DIR"
cmake --build "$DEPS_DIR/build" --parallel

step "Configure fifengine ($FIFE_PRESET, $CXX)"
export PATH="$DEPS_DIR/build-tools/swig/bin:$PATH"
(cd "$FIFE_DIR" && cmake --preset "$FIFE_PRESET" -B "$BUILD_DIR" \
	-DCMAKE_C_COMPILER="$CC" -DCMAKE_CXX_COMPILER="$CXX" \
	-DENABLE_FIFEGUI=ON -DBUILD_PYTHON_BINDINGS=ON -DBUILD_LIBRARY=ON \
	-DCMAKE_PREFIX_PATH="$DEPS_DIR/install;$VCPKG_INSTALLED_DIR/$TRIPLET" \
	-DCMAKE_TOOLCHAIN_FILE="$VCPKG_ROOT/scripts/buildsystems/vcpkg.cmake" \
	-DVCPKG_MANIFEST_MODE=OFF \
	-DVCPKG_TARGET_TRIPLET="$TRIPLET" \
	-DVCPKG_INSTALLED_DIR="$VCPKG_INSTALLED_DIR")

step "Build fifengine (fife + SWIG bindings)"
cmake --build "$BUILD_DIR" --target fife fife_swig fifechan_swig --parallel

step "Install fifengine to $INSTALL_DIR"
cmake --install "$BUILD_DIR" --prefix "$INSTALL_DIR"

step "Done. Run: source development/fife_env.sh"
