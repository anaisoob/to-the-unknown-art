# SPDX-License-Identifier: GPL-2.0-or-later

from unittest.mock import Mock

import pytest

from horizons.gui.mousetools.navigationtool import get_hover_matches


@pytest.mark.parametrize('faint_only', (True, False))
def test_hover_ignores_faint_render_canvas_but_keeps_visible_objects(faint_only):
	visual = object()
	# A faint shadow-catcher canvas registers a hit at the old alpha=0; a
	# visible object registers at either threshold. Exercise actual hover logic.
	def query(area, layer, alpha=0):
		return [visual] if not faint_only or alpha < 32 else []
	camera = Mock()
	camera.getMatchingInstances.side_effect = query
	actual = get_hover_matches(camera, 'objects', 150, 100)
	assert actual == ([] if faint_only else [visual])
	assert camera.getMatchingInstances.call_count == (2 if faint_only else 1)
	assert all(call.args[2] == 32 for call in camera.getMatchingInstances.call_args_list)


def test_nearby_visible_objects_still_use_the_small_selection_radius():
	visual = object()
	camera = Mock()
	camera.getMatchingInstances.side_effect = [[], [visual]]
	assert get_hover_matches(camera, 'objects', 150, 100) == [visual]
	assert all(call.args[2] == 32 for call in camera.getMatchingInstances.call_args_list)
