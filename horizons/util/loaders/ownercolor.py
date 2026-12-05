# SPDX-License-Identifier: GPL-2.0-or-later

"""Cache native owner-coloured frames without changing their alpha or HD anchor."""
import hashlib
from pathlib import Path

from PIL import Image


def owner_colored_frame(base_path, mask_path, rgb, opacity, cache_dir):
	"""Blend only the mask into a native frame; keep picking/outline alpha identical.

	The legacy GL multitexture overlay path can omit owner masks. A cached ordinary
	RGBA frame renders consistently in source/atlas modes, selection and movement.
	"""
	base_path, mask_path = Path(base_path), Path(mask_path)
	base_bytes, mask_bytes = base_path.read_bytes(), mask_path.read_bytes()
	key = hashlib.sha256(base_bytes + mask_bytes + bytes((*rgb, opacity))).hexdigest()
	target = Path(cache_dir) / f'{key}@2x.png'
	if not target.exists():
		with Image.open(base_path) as image, Image.open(mask_path) as mask:
			base, mask = image.convert('RGBA'), mask.convert('RGBA')
			if base.size != mask.size:
				raise ValueError('Owner mask must have the same native dimensions as its frame')
			alpha = mask.getchannel('A').point(lambda a: round(a * opacity / 255))
			colored = Image.composite(Image.new('RGBA', base.size, (*rgb, 255)), base, alpha)
			colored.putalpha(base.getchannel('A'))
			target.parent.mkdir(parents=True, exist_ok=True)
			colored.save(target)
	return str(target)
