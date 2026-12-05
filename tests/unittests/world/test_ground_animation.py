# SPDX-License-Identifier: GPL-2.0-or-later

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import horizons.globals
from horizons.world import ground


@pytest.mark.parametrize('frames', [1, 3])
def test_ground_loads_static_and_animated_tiles(monkeypatch, frames):
	engine = Mock()
	loader = Mock()
	loader.loadResource.return_value.getDuration.return_value = 3840
	loader.loadResource.return_value.getFrameCount.return_value = frames
	image = loader.load_image.return_value
	image.getWidth.return_value = image.getHeight.return_value = 64
	monkeypatch.setattr(horizons.globals, 'fife', SimpleNamespace(
		engine=engine, animationloader=loader, animationmanager=Mock()))
	monkeypatch.setattr(ground, 'fife', Mock())
	monkeypatch.setattr(ground.TileSetLoader, 'get_sets', lambda: {
		'test_tiles': {'straight': {45: {f'{i}.png': i for i in range(frames)}}}})
	cls = SimpleNamespace(id=5, shape='straight', log=Mock())
	ground.GroundClass._loadObject(cls, Mock(return_value=[('test_tiles',)]))
	assert loader.load_image.call_count == frames
	assert image.setYShift.call_count == frames
	engine.getModel.return_value.createObject.return_value.get2dGfxVisual.return_value \
		.addStaticImage.assert_called_once()
	if frames > 1:
		loader.loadResource.assert_called_once_with('test_tiles+straight+45')
		assert cls._animation_actions == {'test_tiles': ('idle_0', 'idle_1', 'idle_2', 'idle_3')}
	else:
		loader.loadResource.assert_not_called()
		assert cls._animation_actions == {}


@pytest.mark.parametrize(('animated', 'enabled'), [(False, True), (True, True), (True, False)])
def test_ground_animation_preserves_rotation_and_does_not_use_randomness(monkeypatch, animated, enabled):
	class Tile(ground.SurfaceTile):
		id = 5
		_fife_objects = {'shore': Mock()}
		_animation_actions = {'shore': ('idle_0', 'idle_1', 'idle_2', 'idle_3') if animated else ()}

	layer = Mock()
	monkeypatch.setenv('UH_COAST_ANIMATION', '1' if enabled else '0')
	monkeypatch.setattr(ground, 'fife', Mock())
	monkeypatch.setattr(horizons.globals, 'db', Mock())
	horizons.globals.db.get_random_tile_set.return_value = 'shore'
	session = SimpleNamespace(view=SimpleNamespace(layers={Tile.layer: layer}))
	tile = Tile(session, 7, -3)
	tile.act(135)
	tile._instance.setRotation.assert_called_once_with(135)
	if animated and enabled:
		phase = ((7 * 73856093) ^ (-3 * 19349663)) % 4
		tile._instance.actRepeat.assert_called_once_with(f'idle_{phase}')
	else:
		tile._instance.actRepeat.assert_not_called()
	tile._instance.setActionRuntime.assert_not_called()


def test_phase_variants_share_frames_and_keep_their_durations(monkeypatch):
	manager = Mock()
	monkeypatch.setattr(horizons.globals, 'fife', SimpleNamespace(animationmanager=manager))
	animation = Mock()
	animation.getFrameCount.return_value = 4
	animation.getFrame.side_effect = ['frame_1', 'frame_2', 'frame_3', 'frame_0']
	animation.getFrameDuration.side_effect = [110, 120, 130, 100]
	shifted = ground._phase_animation(animation, 'shifted', 1)
	assert [call.args for call in shifted.addFrame.call_args_list] == [
		('frame_1', 110), ('frame_2', 120), ('frame_3', 130), ('frame_0', 100)]
	assert [call.args[0] for call in animation.getFrame.call_args_list] == [1, 2, 3, 0]


def test_late_water_tiles_join_the_shared_map_clock():
	from horizons.util.loaders.water import start_animation

	first, late = Mock(), Mock()
	first.getRuntime64.return_value = 8100
	late.getRuntime64.return_value = 17250
	start_animation(first, 'idle_0')
	start_animation(late, 'idle_0')
	first.actRepeat.assert_called_once_with('idle_0')
	first.setActionRuntime64.assert_called_once_with(100)
	late.setActionRuntime64.assert_called_once_with(1250)
