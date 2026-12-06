"""Bow foam stays attached; only stationary stern foam is left on the water."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from PIL import Image

from horizons.util.loaders.loader import GeneralLoader
from horizons.world import wakes


def _emitter(mocker):
	manager = wakes.Wakes.__new__(wakes.Wakes)
	manager.session = SimpleNamespace(view=SimpleNamespace(layers={wakes.LAYERS.WAKE: MagicMock()}))
	manager.patches = []
	manager._bows = {}
	manager._tracks = {}
	manager._object = object()
	patch = mocker.patch.object(wakes, '_Patch')
	patch.side_effect = lambda *args, **kwargs: MagicMock()
	return manager, patch


@pytest.mark.parametrize('heading', [(1, 0), (0, 1), (-0.6, 0.8)])
def test_bow_foam_stays_at_hull_and_reuses_instances(mocker, heading):
	manager, patch = _emitter(mocker)
	hx, hy = heading
	manager._place_bow(7, 10, 20, hx, hy, wakes.DEFAULT_HULL, 1.2)
	crests = manager._bows[7]
	assert patch.call_count == 2
	assert manager.patches == []
	for side, call in zip((-1, 1), patch.call_args_list, strict=True):
		_, _, action, x, y, fx, fy, strength = call.args
		assert action == 'foam'
		assert (x - 10) * hx + (y - 20) * hy == pytest.approx(wakes.DEFAULT_HULL[0] * 0.85)
		assert ((x - 10) * -hy + (y - 20) * hx) * side == pytest.approx(wakes.DEFAULT_HULL[1])
		assert fx * hx + fy * hy < 0
		assert strength == 1
		assert call.kwargs == {'repeat': True}
	manager._place_bow(7, 10 + hx, 20 + hy, hx, hy, wakes.DEFAULT_HULL, 0.3)
	assert manager._bows[7] == crests
	assert patch.call_count == 2
	for crest in crests:
		crest.place.assert_called_once()
		assert crest.place.call_args.args[-1] == pytest.approx(0.25)


def test_drop_leaves_only_one_stern_patch(mocker):
	manager, patch = _emitter(mocker)
	manager.drop(10, 20, 1, 0, wakes.DEFAULT_HULL, 1.2)
	patch.assert_called_once()
	_, _, action, x, y, hx, hy, strength = patch.call_args.args
	assert action == 'trail'
	assert x == pytest.approx(10 - wakes.DEFAULT_HULL[0])
	assert abs(y - 20) <= wakes.DEFAULT_HULL[1] / 2
	assert (hx, hy) == (1, 0)
	assert strength == pytest.approx(0.65)
	assert len(manager.patches) == 1


@pytest.mark.parametrize('reason', ['stopped', 'offscreen', 'removed', 'teleported'])
def test_bow_foam_disappears_when_ship_no_longer_sails_here(mocker, reason):
	manager, _ = _emitter(mocker)
	crests = (MagicMock(), MagicMock())
	manager._bows[1] = crests
	ship = SimpleNamespace(worldid=1, is_moving=lambda: reason != 'stopped', _instance=MagicMock())
	ship._instance.getLocationRef.return_value.getExactLayerCoordinates.return_value = SimpleNamespace(x=10, y=0)
	manager._tracks = {1: wakes._Track(0, 0)}
	manager.session.world = SimpleNamespace(ships=[] if reason == 'removed' else [ship])
	manager.session.view.visible_test = lambda margin: lambda x, y: reason != 'offscreen'
	manager._follow_ships(0.04)
	assert manager._bows == {}
	deleted = manager.layer.deleteInstance.call_args_list
	assert [call.args[0] for call in deleted] == [crest.instance for crest in crests]


def test_interpolated_stern_drops_remain_evenly_spaced(mocker):
	manager, _ = _emitter(mocker)
	coords = SimpleNamespace(x=0.5, y=0)
	ship = SimpleNamespace(worldid=1, _action_set_id='as_huker0', is_moving=lambda: True,
	                       _instance=MagicMock())
	ship._instance.getLocationRef.return_value.getExactLayerCoordinates.return_value = coords
	manager.session.world = SimpleNamespace(ships=[ship])
	manager.session.view.visible_test = lambda margin: lambda x, y: True
	manager._tracks = {1: wakes._Track(0, 0)}
	manager.drop = MagicMock()
	manager._place_bow = MagicMock()
	manager._follow_ships(0.25)
	assert [call.args[0] for call in manager.drop.call_args_list] == pytest.approx([0.16, 0.32, 0.48])
	assert all(call.args[-1] == 2 for call in manager.drop.call_args_list)
	assert manager._tracks[1].sailed == pytest.approx(0.02)


def test_fleet_budget_includes_attached_crests(mocker):
	manager, patch = _emitter(mocker)
	manager.patches = [object()] * (wakes.MAX_PATCHES - 2)
	manager._bows[1] = (MagicMock(), MagicMock())
	manager.drop(0, 0, 1, 0, wakes.DEFAULT_HULL)
	manager._place_bow(2, 0, 0, 1, 0, wakes.DEFAULT_HULL, 1.2)
	patch.assert_not_called()


@pytest.mark.parametrize('action', ['foam', 'foam_small', 'trail', 'trail_small'])
def test_bow_art_loops_locally_and_only_stern_art_dissolves(action):
	folder = Path('content/gfx/units/water/as_foam0') / action
	rotations = GeneralLoader._load_rotation(str(folder))
	assert set(rotations) == set(range(0, 360, 45))
	for rotation, frames in rotations.items():
		assert len(frames) == 14
		assert max(frames.values()) == pytest.approx(wakes.LIFETIME)
		first = Image.open(folder / str(rotation) / '0@2x.png').convert('RGBA')
		last = Image.open(folder / str(rotation) / '13@2x.png').convert('RGBA')
		if action.startswith('foam'):
			assert first.getchannel('A').getbbox() is not None
			assert first.tobytes() == last.tobytes()
		else:
			assert last.getchannel('A').getbbox() is None
			# No part of the trail grows or moves after emission: each pixel only fades.
			previous = first.getchannel('A').tobytes()
			for frame in range(1, 14):
				alpha = Image.open(folder / str(rotation) / f'{frame}@2x.png').getchannel('A').tobytes()
				assert all(b <= a for a, b in zip(previous, alpha, strict=True))
				previous = alpha


def test_foam_can_be_disabled_without_loading_or_scheduling_it(mocker, monkeypatch):
	monkeypatch.setenv('UH_SHIP_FOAM', '0')
	resources = mocker.patch.object(wakes.ActionSetLoader, 'get_sets')
	scheduler = mocker.patch.object(wakes, 'ExtScheduler')
	manager = wakes.Wakes(SimpleNamespace())
	assert manager.patches == []
	assert manager._bows == {}
	resources.assert_not_called()
	scheduler.assert_not_called()
	manager.end()
	scheduler.return_value.rem_all_classinst_calls.assert_called_once_with(manager)
