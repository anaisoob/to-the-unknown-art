#!/usr/bin/env bash
# Make the cannon shots (content/audio/sounds/cannon0..2.ogg, mono) from the recording
# "cannon fire" by Thimras, CC0, https://opengameart.org/content/cannon-fire (part of
# "battle at sea": https://opengameart.org/content/battle-at-sea).
# Three variants a little lower and higher in pitch, so a broadside does not sound like
# one clip repeated; peaks at -1 dB (the recording goes above 0 dB when decoded),
# shortened to the audible part with a fade at the end. Needs curl and ffmpeg.
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
curl -sfL -o "$tmp/cannon_fire.ogg" https://opengameart.org/sites/default/files/cannon_fire_0.ogg
i=0
for rate in 0.94 1.0 1.07; do
	ffmpeg -v error -y -i "$tmp/cannon_fire.ogg" -ac 1 \
		-af "asetrate=48000*$rate,aresample=44100,atrim=0:2.6,afade=t=out:st=2.0:d=0.6,alimiter=limit=0.89:level=false" \
		-c:a libvorbis -q:a 8 "content/audio/sounds/cannon$i.ogg"
	i=$((i + 1))
done
