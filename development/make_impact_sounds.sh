#!/usr/bin/env bash
# Make the sounds of cannon balls arriving (content/audio/sounds/, mono):
#   cannon_hit.ogg     a ball hits a ship   ("cannon_hit_ship_short")
#   cannon_splash.ogg  a ball falls into the water ("cannon_miss")
#   ship_sinking.ogg   a ship breaks up and sinks ("ship_destroyed_short", first 5 s)
# from "battle at sea" by Thimras, CC0, https://opengameart.org/content/battle-at-sea .
# Peaks at -1 dB (the recordings go above 0 dB when decoded). Needs curl and ffmpeg.
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
base=https://opengameart.org/sites/default/files
curl -sfL -o "$tmp/hit.ogg" "$base/cannon_hit_ship_short.ogg"
curl -sfL -o "$tmp/miss.ogg" "$base/cannon_miss_1.ogg"
curl -sfL -o "$tmp/sink.ogg" "$base/ship_destroyed_short.ogg"
ffmpeg -v error -y -i "$tmp/hit.ogg" -ac 1 \
	-af "atrim=0:2.6,afade=t=out:st=1.9:d=0.7,alimiter=limit=0.89:level=false" \
	-ar 44100 -c:a libvorbis -q:a 8 content/audio/sounds/cannon_hit.ogg
ffmpeg -v error -y -i "$tmp/miss.ogg" -ac 1 \
	-af "afade=t=out:st=1.2:d=0.45,alimiter=limit=0.89:level=false" \
	-ar 44100 -c:a libvorbis -q:a 8 content/audio/sounds/cannon_splash.ogg
ffmpeg -v error -y -i "$tmp/sink.ogg" -ac 1 \
	-af "atrim=0.2:5.0,asetpts=PTS-STARTPTS,afade=t=out:st=3.6:d=1.2,alimiter=limit=0.89:level=false" \
	-ar 44100 -c:a libvorbis -q:a 8 content/audio/sounds/ship_sinking.ogg
