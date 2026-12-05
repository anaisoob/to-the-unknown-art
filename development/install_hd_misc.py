# SPDX-License-Identifier: GPL-2.0-or-later
"""Install native-HD sets that replace an SD set frame by frame (N.png -> N@2x.png).

	uv run --no-project --with pillow python -m development.install_hd_misc SET...

SET is a key of SETS. The rendered set must have exactly the SD set's frames and timing
folders, each image twice the SD size. The SD frames are kept, with their hashes, under
external/uh-gfx/<set>/original-sd (UH_EXTERNAL= another external/ folder).
"""
import hashlib
import json
import os
import shutil
import struct
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
EXTERNAL = Path(os.environ.get('UH_EXTERNAL', ROOT / 'external'))
STAGED = ROOT / 'dist/hd-buildings/screenshots'
# set -> (folder in content/gfx, rendered folder under STAGED)
SETS = {
	'as_buoy0': ('misc/buoys/as_buoy0', 'hd-buoy/native/as_buoy0'),
	'as_foam0': ('units/water/as_foam0', 'hd-foam/native/as_foam0'),
	'as_combatfx0': ('units/effects/as_combatfx0', 'hd-combatfx/native/as_combatfx0'),
}


def digest(path):
	return hashlib.sha256(path.read_bytes()).hexdigest()


def strip_png_text(path):
	"""Remove text chunks (render dates) so equal images give equal files."""
	data = path.read_bytes()
	out, pos = [data[:8]], 8
	while pos < len(data):
		length, kind = struct.unpack('>I4s', data[pos:pos + 8])
		end = pos + 12 + length
		if kind not in (b'tEXt', b'zTXt', b'iTXt'):
			out.append(data[pos:end])
		pos = end
	path.write_bytes(b''.join(out))


def files(folder, pattern):
	return sorted(str(p.relative_to(folder)) for p in folder.rglob(pattern))


def install(set_id):
	target = ROOT / 'content/gfx' / SETS[set_id][0]
	source = STAGED / SETS[set_id][1]
	archive = EXTERNAL / 'uh-gfx' / set_id / 'original-sd'
	if not archive.exists():
		assert not list(target.rglob('*@2x.png')), 'already HD'
		shutil.copytree(target, archive / set_id)
		hashes = {str(p.relative_to(archive)): digest(p) for p in sorted((archive / set_id).rglob('*.png'))}
		(archive / 'original-hashes.json').write_text(json.dumps(hashes, indent=2) + '\n')
	sd = archive / set_id
	assert sorted(f.replace('@2x', '') for f in files(source, '*.png')) == files(sd, '*.png'), set_id
	assert files(source, '.keepme') == files(sd, '.keepme'), set_id
	for name in files(sd, '*.png'):
		with Image.open(sd / name) as small, Image.open(source / name.replace('.png', '@2x.png')) as big:
			assert big.mode == 'RGBA' and big.size == (2 * small.width, 2 * small.height), name
	for path in target.rglob('*.png'):
		path.unlink()
	for name in files(source, '*.png'):
		destination = target / name
		destination.parent.mkdir(parents=True, exist_ok=True)
		shutil.copyfile(source / name, destination)
		strip_png_text(destination)
	print(set_id, len(files(target, '*.png')), 'HD frames')


def main():
	for set_id in sys.argv[1:] or SETS:
		install(set_id)


if __name__ == '__main__':
	main()
