# shellcheck shell=bash
# Source this file (bash) to use the fifengine built by development/build_fife.sh:
#   source development/fife_env.sh
# Sets PYTHONPATH / LD_LIBRARY_PATH; with --headless also the software-GL
# settings used by CI (run under xvfb-run).

_uh_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
_fife_dir="${FIFE_DIR:-$(dirname "$_uh_dir")/fifengine}"
_out="$_fife_dir/out"

_fife_py="$(find "$_out/install" -path '*/fife/__init__.py' -print -quit 2>/dev/null)"
_fife_lib="$(find "$_out/build/uh" -name 'libfifengine.so*' -print -quit 2>/dev/null)"
_chan_lib="$(find "$_out/fife-dependencies" "$_fife_dir/vcpkg_installed" -name 'libfifechan*.so*' -print -quit 2>/dev/null)"

if [ -z "$_fife_py" ]; then
	echo "fife_env.sh: no FIFE install under $_out/install, run development/build_fife.sh" >&2
else
	_site="$(dirname "$(dirname "$_fife_py")")"
	export PYTHONPATH="$_site${PYTHONPATH:+:$PYTHONPATH}"
	export LD_LIBRARY_PATH="${_fife_lib:+$(dirname "$_fife_lib"):}${_chan_lib:+$(dirname "$_chan_lib"):}$_fife_dir/vcpkg_installed/x64-linux/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi

if [ "${1:-}" = "--headless" ]; then
	export SDL_VIDEODRIVER=x11 SDL_AUDIODRIVER=dummy
	export LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe MESA_GL_VERSION_OVERRIDE=3.3
fi

unset _uh_dir _fife_dir _out _fife_py _fife_lib _chan_lib _site
