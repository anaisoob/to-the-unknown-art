# SPDX-License-Identifier: GPL-2.0-or-later

import os
from pathlib import Path

import horizons.globals
from tests.gui import gui_test


@gui_test(use_fixture='plain', timeout=60)
def test_coast_animation_advances(gui):
	coast = [tile for island in gui.session.world.islands
	         for tile in island.ground_map.values() if tile.id == 5]
	assert coast
	assert all(tile._instance.getCurrentAction() is not None for tile in coast)
	tile = next(tile for tile in coast if tile.shape == 'straight')
	instance = tile._instance
	animation = instance.getCurrentAction().get2dGfxVisual().getAnimationByAngle(tile.rotation)
	assert animation.getFrameCount() == 32
	assert {tile._instance.getCurrentAction().getName() for tile in coast} == {'idle_0'}
	gui.session.view.center(tile.x, tile.y)
	gui.run(0.2)
	before = animation.getFrameIndex(instance.getActionRuntime())
	preview = os.environ.get('UH_COAST_PREVIEW_DIR')
	if preview:
		Path(preview).mkdir(parents=True, exist_ok=True)
		horizons.globals.fife.engine.getRenderBackend().captureScreen(str(Path(preview) / 'coast-before.png'))
	gui.run(0.48)
	assert animation.getFrameIndex(instance.getActionRuntime()) != before
	if preview:
		horizons.globals.fife.engine.getRenderBackend().captureScreen(str(Path(preview) / 'coast-after.png'))
