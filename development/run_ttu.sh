#!/usr/bin/env bash
# Start a To The Unknown build from dist/ without typing its folder name.
#
# Builds live unpacked in dist/<branch>/to-the-unknown-<version>-linux-x86_64/.
# development/package_linux.sh copies this script to dist/run_ttu.
#
#   dist/run_ttu                 one build: start it; several: ask which branch
#   dist/run_ttu water           start the build of branch folder "water"
#   dist/run_ttu -- --debug      arguments after -- go to the game
#   INCLUDE_MULTIPLAYER=true dist/run_ttu   environment variables reach the game
#
# With several builds in one branch folder the newest one is used.

set -euo pipefail

dist_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# also works when called as development/run_ttu.sh from the checkout
if [ "$(basename "$dist_dir")" = development ]; then
	dist_dir="$(dirname "$dist_dir")/dist"
fi

wanted=""
if [ $# -gt 0 ] && [ "$1" != "--" ]; then
	wanted="$1"
	shift
fi
if [ $# -gt 0 ] && [ "$1" = "--" ]; then
	shift
fi

# newest build (by modification time) in a branch folder, or nothing
newest_build() {
	local game newest="" newest_time=0 t
	for game in "$1"/to-the-unknown-*/to-the-unknown; do
		[ -x "$game" ] || continue
		t="$(stat -c %Y "$game")"
		if [ "$t" -gt "$newest_time" ]; then
			newest="$game"
			newest_time="$t"
		fi
	done
	printf '%s' "$newest"
}

branches=()
games=()
for dir in "$dist_dir"/*/; do
	[ -d "$dir" ] || continue
	game="$(newest_build "${dir%/}")"
	[ -n "$game" ] || continue
	branches+=("$(basename "$dir")")
	games+=("$game")
done

if [ ${#games[@]} -eq 0 ]; then
	echo "run_ttu: no builds in $dist_dir/<branch>/to-the-unknown-*/" >&2
	exit 1
fi

choice=""
if [ -n "$wanted" ]; then
	for i in "${!branches[@]}"; do
		if [ "${branches[$i]}" = "$wanted" ]; then
			choice="$i"
		fi
	done
	if [ -z "$choice" ]; then
		echo "run_ttu: no build for '$wanted'; there are: ${branches[*]}" >&2
		exit 1
	fi
elif [ ${#games[@]} -eq 1 ]; then
	choice=0
else
	echo "Builds in $dist_dir:"
	for i in "${!branches[@]}"; do
		build="$(basename "$(dirname "${games[$i]}")")"
		built="$(date -r "${games[$i]}" '+%Y-%m-%d %H:%M')"
		printf '  %d) %-24s %s  (%s)\n' "$((i + 1))" "${branches[$i]}" "$build" "$built"
	done
	while true; do
		read -r -p "Which one? [1-${#games[@]}, q to quit] " answer || exit 1
		case "$answer" in
			q|Q) exit 0 ;;
		esac
		if [[ "$answer" =~ ^[0-9]+$ ]] && [ "$answer" -ge 1 ] && [ "$answer" -le ${#games[@]} ]; then
			choice=$((answer - 1))
			break
		fi
		# a branch name works too
		for i in "${!branches[@]}"; do
			if [ "${branches[$i]}" = "$answer" ]; then
				choice="$i"
			fi
		done
		[ -n "$choice" ] && break
		echo "Please enter a number between 1 and ${#games[@]}."
	done
fi

game="${games[$choice]}"
echo "Starting ${branches[$choice]}: $game"
exec "$game" "$@"
