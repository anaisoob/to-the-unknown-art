# SPDX-License-Identifier: GPL-2.0-or-later

"""HD images (0@2x.png) are drawn at half their pixels and placed by that size."""

from horizons.util.loaders.sqliteanimationloader import place_image


class FakeImage:
	def __init__(self, width, height):
		self.width, self.height = width, height
		self.scale = self.yshift = None

	def getWidth(self):
		return self.width

	def getHeight(self):
		return self.height

	def setScale(self, scale):
		self.scale = scale

	def setYShift(self, shift):
		self.yshift = shift


def test_an_ordinary_image_keeps_its_size():
	img = FakeImage(128, 128)
	place_image(img, 'content/gfx/buildings/x/as_x0/idle/45/0.png')
	assert img.scale == 1.0
	assert img.yshift == 128 // 4 - 128 // 2


def test_an_hd_image_is_placed_like_the_ordinary_one():
	img = FakeImage(256, 256)
	place_image(img, 'content/gfx/buildings/x/as_x0/idle/45/0@2x.png')
	assert img.scale == 0.5
	assert img.yshift == 128 // 4 - 128 // 2


def test_mushrooms_keep_the_same_ground_anchor_in_sd_and_hd():
	# Visual prop sizing must compose with native HD scaling and work for
	# atlas/source paths. Other ambient graphics keep their own size.
	for name in range(6):
		for pixels, frame in ((64, '000.png'), (128, '000@2x.png')):
			img = FakeImage(pixels, pixels)
			place_image(img, f'content/gfx/terrain/ambient/as_mushroom{name}/idle/45/{frame}')
			assert img.scale == (0.7 if pixels == 64 else 0.35)
			assert img.yshift == 45 // 4 - 45 // 2
	rock = FakeImage(64, 64)
	place_image(rock, 'content/gfx/terrain/ambient/as_rock0/idle/45/000.png')
	assert rock.scale == 1


def test_existing_unloaded_ground_image_is_loaded_before_placement(monkeypatch):
	from types import SimpleNamespace

	import horizons.globals
	from horizons.util.loaders.sqliteanimationloader import SQLiteAnimationLoader
	from horizons.util.loaders.tilesetloader import TileSetLoader

	path = 'ts_x/straight/45/0@2x.png'
	image = FakeImage(0, 0)
	class Manager:
		def exists(self, name):
			return True

		def get(self, name):
			return image # an allocated resource with no loaded surface yet

		def load(self, name):
			image.width = image.height = 128
			return image

	monkeypatch.setattr(horizons.globals, 'fife', SimpleNamespace(imagemanager=Manager()))
	monkeypatch.setattr(TileSetLoader, 'get_sets', lambda: {'ts_x': {'straight': {45: {path: 1}}}})
	loaded = SQLiteAnimationLoader().load_image(path, 'ts_x', 'straight', 45)
	place_image(loaded, path)
	assert loaded.scale == 0.5
	assert loaded.yshift == -16
