# SPDX-License-Identifier: GPL-2.0-or-later
"""Inventory animation caches must distinguish pile sizes and place HD frames."""
from types import SimpleNamespace

import pytest

import horizons.globals
from horizons.component.inventoryoverlaycomponent import InventoryOverlayComponent
from tests.unittests.util.test_place_image import FakeImage


@pytest.mark.parametrize('atlas', (False, True))
def test_inventory_levels_keep_distinct_hd_frames(monkeypatch, atlas):
	animations = {}
	images = {}
	attached = []

	def create(name):
		frames = []
		animation = SimpleNamespace(frames=frames, addFrame=lambda image, duration: frames.append((image, duration)))
		animations[name] = animation
		return animation

	def load(path):
		if path not in images:
			images[path] = FakeImage(384, 320)
		return images[path]

	manager = SimpleNamespace(exists=lambda name: name in animations, create=create,
	                          getPtr=lambda name: animations[name])
	monkeypatch.setattr(horizons.globals, 'fife', SimpleNamespace(
		animationmanager=manager, imagemanager=SimpleNamespace(load=load)))
	instance = SimpleNamespace(
		getCurrentAction=lambda: SimpleNamespace(getName=lambda: 'idle_as_lumberjack0'),
		isAnimationOverlay=lambda name: True,
		addAnimationOverlay=lambda *args: attached.append(args),
	)
	component = InventoryOverlayComponent()
	component.instance = SimpleNamespace(_instance=instance)
	paths = [f'content/gfx/buildings/sailors/lumberjack/as_lumberjack0/logs_{level}/45/0@2x.png'
	         for level in (1, 5)]
	for path in (*paths, paths[0]):
		frame_data = [1.0, 0, 0, 0, 384, 320] if atlas else 1.0
		component.add_overlay({45: {path: frame_data}}, 20)
	assert len(animations) == 2
	assert attached[0][-1] is not attached[1][-1]
	assert attached[0][-1] is attached[2][-1]
	for index, path in enumerate(paths):
		assert attached[index][-1].frames == [(images[path], 1000)]
		assert (images[path].scale, images[path].yshift) == (0.5, -32)
