# SPDX-License-Identifier: GPL-2.0-or-later

"""Owner masks must share the base sprite's logical size and ground anchor."""
from types import SimpleNamespace

import pytest

import horizons.component.coloroverlaycomponent as overlays
import horizons.globals
from tests.unittests.util.test_place_image import FakeImage


@pytest.mark.parametrize('atlas', (False, True))
@pytest.mark.parametrize('pixels,suffix,scale', ((192, '', 1), (384, '@2x', 0.5)))
def test_owner_mask_is_placed_before_animation_frame(monkeypatch, atlas, pixels, suffix, scale):
	path = f'content/gfx/units/ships/merchants/as_huker0/color_idle/45/0{suffix}.png'
	image = FakeImage(pixels, pixels)
	frame_data = [1.0, 0, 0, 0, pixels, pixels] if atlas else 1.0
	monkeypatch.setattr(overlays.ActionSetLoader, 'get_set', lambda name: {
		'color_idle': {45: {path: frame_data}},
	})
	frames = []

	def add_frame(img, duration):
		# The loader returns raw dimensions; the component must place the mask
		# before adding it to the action's owner-colour animation.
		assert (img.scale, img.yshift) == (scale, -48)
		frames.append((img, duration))

	animation = SimpleNamespace(addFrame=add_frame)
	manager = SimpleNamespace(exists=lambda name: False, create=lambda name: animation)
	loader = SimpleNamespace(load_image=lambda *args: image)
	monkeypatch.setattr(horizons.globals, 'fife', SimpleNamespace(animationmanager=manager, animationloader=loader))
	monkeypatch.setattr(overlays, 'fife', SimpleNamespace(OverlayColors=lambda anim: anim))
	attached = []
	instance = SimpleNamespace(
		getCurrentAction=lambda: SimpleNamespace(getName=lambda: 'idle_as_huker0'),
		isAnimationOverlay=lambda name: True,
		addColorOverlay=lambda *args: attached.append(args),
	)
	component = overlays.ColorOverlayComponent()
	component.instance = SimpleNamespace(_action_set_id='as_huker0', _instance=instance)
	component.add_overlay('color_idle', 0)
	assert frames == [(image, 1000)]
	assert attached == [('idle_as_huker0', 45, 0, animation)]
