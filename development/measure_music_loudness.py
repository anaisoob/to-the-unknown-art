#!/usr/bin/env python3
# ###################################################
# Copyright (C) 2008-2017 The Unknown Horizons Team
# team@unknown-horizons.org
# This file is part of Unknown Horizons.
#
# Unknown Horizons is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the
# Free Software Foundation, Inc.,
# 51 Franklin St, Fifth Floor, Boston, MA  02110-1301  USA
# ###################################################

"""Measure the loudness of every music track and write content/audio/music/tracks.yaml.

The game plays each track with a gain that brings it to the same loudness
(horizons/engine/sound.py); the files themselves stay untouched. tracks.yaml also
holds the title shown to the player (settings, "now playing"): titles already in the
file are kept, a new track gets one from its file name, edit it by hand if needed.
Run this after adding or replacing a track (tests/unittests/test_music_loudness.py
fails until then):

    development/measure_music_loudness.py

Needs ffmpeg. Loudness is the integrated loudness of EBU R 128 in LUFS.
"""

import os
import re
import subprocess
import sys

import yaml

MUSIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'content', 'audio', 'music')
OUTPUT = os.path.join(MUSIC_DIR, 'tracks.yaml')


def music_files(music_dir=MUSIC_DIR):
	"""Paths of all tracks relative to *music_dir*, with '/' as separator."""
	found = []
	for root, _dirs, files in os.walk(music_dir):
		for name in files:
			if name.endswith('.ogg'):
				path = os.path.relpath(os.path.join(root, name), music_dir)
				found.append(path.replace(os.sep, '/'))
	return sorted(found)


def measure(path):
	"""Integrated loudness of *path* in LUFS."""
	result = subprocess.run(
		['ffmpeg', '-nostdin', '-hide_banner', '-i', path, '-af', 'ebur128', '-f', 'null', '-'],
		capture_output=True, text=True, check=True)
	summary = result.stderr[result.stderr.rindex('Summary:'):]
	return float(re.search(r'I:\s*(-?[\d.]+) LUFS', summary).group(1))


def title_from_file_name(name):
	"""'menu/main_theme.ogg' -> 'Main theme'"""
	title = os.path.splitext(os.path.basename(name))[0].replace('_', ' ').strip()
	return title[:1].upper() + title[1:]


def main():
	try:
		with open(OUTPUT, encoding='utf-8') as f:
			old = yaml.safe_load(f) or {}
	except OSError:
		old = {}
	lines = [
		'# Music tracks below content/audio/music: the title shown to the player and the',
		'# integrated loudness (EBU R 128, LUFS) the game evens out (horizons/engine/sound.py).',
		'# Written by development/measure_music_loudness.py, which keeps the titles; run it',
		'# after adding a track, then fix the title of the new track by hand if needed.',
	]
	for name in music_files():
		lufs = measure(os.path.join(MUSIC_DIR, name))
		title = (old.get(name) or {}).get('title') or title_from_file_name(name)
		print(f'{lufs:6.1f} LUFS  {name}  ({title})')
		lines.append(f'{yaml.safe_dump(name).splitlines()[0]}:')
		lines.append(f'  title: {yaml.safe_dump(title).splitlines()[0]}')
		lines.append(f'  loudness: {lufs:.1f}')
	with open(OUTPUT, 'w', encoding='utf-8') as f:
		f.write('\n'.join(lines) + '\n')
	print('written', os.path.relpath(OUTPUT))


if __name__ == '__main__':
	sys.exit(main())
