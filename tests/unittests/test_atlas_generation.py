# SPDX-License-Identifier: GPL-2.0-or-later

import pickle
from types import SimpleNamespace

import pytest
from PIL import Image

import horizons.globals


@pytest.fixture
def atlas_module(monkeypatch, tmp_path):
	# The standalone generator installs its own engine stub during import.
	with monkeypatch.context() as patch:
		patch.setattr(horizons.globals, 'fife', horizons.globals.fife)
		from horizons.engine import generate_atlases
	monkeypatch.setattr(generate_atlases.PATHS, 'ATLAS_FILES_DIR', str(tmp_path / 'atlas'))
	return generate_atlases


def test_packing_reserves_borders_and_keeps_original_dimensions(atlas_module, tmp_path):
	book = atlas_module.AtlasBook(0, 8)
	for index, position in enumerate(((1, 1), (5, 1), (1, 5), (5, 5))):
		path = tmp_path / f'{index}.png'
		Image.new('RGBA', (2, 2)).save(path)
		assert book.add(2, 2, str(path))
		entry = book.location[str(path)]
		assert (entry.x, entry.y, entry.width, entry.height) == (*position, 2, 2)
	assert not book.add(2, 2, str(path))
	assert not atlas_module.AtlasBook(0, 3).add(2, 2, str(path))


def test_saved_atlas_extrudes_edges_and_corners_with_alpha(atlas_module, tmp_path):
	book = atlas_module.AtlasBook(0, 10)
	for index in range(2):
		image = Image.new('RGBA', (2, 2))
		image.putdata([(255, 0, index, 255), (0, 255, index, 128),
		               (0, 0, 255, 0), (255, 255, index, 64)])
		path = tmp_path / f'{index}.png'
		image.save(path)
		assert book.add(2, 2, str(path))
	book.save()
	with Image.open(book.path) as atlas:
		for path, entry in book.location.items():
			with Image.open(path) as image:
				for dy in range(-1, entry.height + 1):
					for dx in range(-1, entry.width + 1):
						expected = image.getpixel((min(max(dx, 0), 1), min(max(dy, 0), 1)))
						assert atlas.getpixel((entry.x + dx, entry.y + dy)) == expected
		assert atlas.getpixel((9, 9)) == (0, 0, 0, 0)


def test_old_unpadded_atlas_cache_is_rejected(atlas_module, monkeypatch, tmp_path):
	metadata = tmp_path / 'atlas.cache'
	metadata.write_bytes(pickle.dumps(SimpleNamespace(version=1, max_size=2048)))
	monkeypatch.setattr(atlas_module.PATHS, 'ATLAS_METADATA_PATH', str(metadata))
	monkeypatch.setattr(atlas_module.AtlasGenerator, 'check_files', lambda: True)
	assert atlas_module.AtlasGenerator.load(2048) is None
