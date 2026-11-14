#!/usr/bin/env bash
# Make the sound of an attack order (content/audio/sounds/attack_order.ogg, mono): the
# first horn call of "War Horns" by Eldritch Grim, CC0,
# https://opengameart.org/content/war-horns . Needs curl and ffmpeg.
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
curl -sfL -o "$tmp/war_horns.wav" https://opengameart.org/sites/default/files/war_horns.wav
ffmpeg -v error -y -i "$tmp/war_horns.wav" -ac 1 \
	-af "atrim=0.24:2.14,asetpts=PTS-STARTPTS,afade=t=in:d=0.05,afade=t=out:st=1.3:d=0.7,loudnorm=I=-18:TP=-2" \
	-ar 44100 -c:a libvorbis -q:a 8 content/audio/sounds/attack_order.ogg
