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
