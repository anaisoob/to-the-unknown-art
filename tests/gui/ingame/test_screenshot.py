# SPDX-License-Identifier: GPL-2.0-or-later

import os
import shutil
import tempfile
from pathlib import Path
from unittest import mock

from fife import fife
from PIL import Image, ImageStat

import horizons.globals
import horizons.main
from horizons.constants import PATHS
from tests.gui import gui_test


@gui_test(use_fixture='plain', timeout=60)
def test_screenshot_shortcut_captures_a_finished_frame(gui):
	"""The key event may arrive with an empty backbuffer, before the scene is drawn."""
	gui.session.speed_set(0)
	gui.run()
	backend = horizons.globals.fife.engine.getRenderBackend()
	event = mock.Mock()
	event.isConsumed.return_value = False
	event.getKey.return_value = fife.Key(fife.Key.S)
	event.isControlPressed.return_value = True
	event.isShiftPressed.return_value = False
	with tempfile.TemporaryDirectory() as folder, mock.patch.object(PATHS, 'SCREENSHOT_DIR', folder):
		# Paint an empty backbuffer without exposing backend-specific SDL methods.
		width, height = backend.getWidth(), backend.getHeight()
		blank = horizons.globals.fife.targetrenderer.createRenderTarget('screenshot_blank', width, height)
		blank.addQuad('blank', fife.Point(0, 0), fife.Point(0, height),
		              fife.Point(width, height), fife.Point(width, 0), 0, 0, 0)
		blank.render()
		horizons.main.gui.mainlistener.keyPressed(event)
		gui.run()
		gui.run()
		files = list(Path(folder).glob('*.png'))
		assert len(files) == 1
		with Image.open(files[0]) as image:
			assert image.mode == 'RGB'
			assert image.width > 100 and image.height > 100
			assert max(ImageStat.Stat(image).stddev) > 15, 'screenshot is a blank backbuffer'
		preview = os.environ.get('UH_TEST_SCREENSHOT')
		if preview:
			Path(preview).parent.mkdir(parents=True, exist_ok=True)
			shutil.copyfile(files[0], preview)
