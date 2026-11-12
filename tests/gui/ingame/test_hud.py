# ###################################################
# Copyright (C) 2008-2017 The Unknown Horizons Team
# team@unknown-horizons.org
# This file is part of Unknown Horizons.
#
# Unknown Horizons is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the
# Free Software Foundation, Inc.,
# 51 Franklin St, Fifth Floor, Boston, MA  02110-1301  USA
# ###################################################

from unittest import mock

from fife import fife
from fife.extensions.pychan.widgets import Container, ImageButton

from tests.gui import gui_test


@gui_test(use_dev_map=True, timeout=60)
def test_hud(gui):
	"""
	Click on some buttons at the ingame menu.
	"""

	gui.trigger('mainhud/zoomOut')
	gui.trigger('mainhud/zoomIn')
	gui.trigger('mainhud/rotateRight')
	gui.trigger('mainhud/rotateLeft')

	gui.trigger('mainhud/logbook')
	gui.trigger('captains_log/okButton')

	gui.trigger('mainhud/build')
	gui.trigger('mainhud/diplomacyButton')


def _rect(widget):
	x, y = widget.getAbsolutePos()
	return x, y, x + widget.width, y + widget.height


def _overlap(a, b):
	return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


@gui_test(use_dev_map=True, timeout=60)
def test_hud_buttons_are_not_covered(gui):
	"""No container drawn after a minimap button lies over it: it would take the mouse
	(the rotate buttons could not be clicked and showed no tooltip)."""
	mainhud = gui.session.ingame_gui.mainhud
	order = [] # widgets in drawing order, later ones on top
	def walk(widget):
		order.append(widget)
		for child in getattr(widget, 'children', []):
			walk(child)
	walk(mainhud)

	def ancestors(widget):
		while widget is not None:
			yield widget
			widget = widget.parent

	buttons = [w for w in order if isinstance(w, ImageButton)]
	assert {'rotateLeft', 'rotateRight', 'zoomIn', 'build'} <= {b.name for b in buttons}
	for button in buttons:
		later = order[order.index(button) + 1:]
		covering = [w.name for w in later
		            if isinstance(w, Container) and w not in ancestors(button)
		            and button not in ancestors(w) and _overlap(_rect(w), _rect(button))]
		assert not covering, (button.name, covering)


@gui_test(use_dev_map=True, timeout=60)
def test_side_mouse_buttons_rotate_the_map(gui):
	cam = gui.session.view.cam
	start = cam.getRotation()
	for button, expected in ((fife.MouseEvent.X2, (start - 90) % 360),
	                         (fife.MouseEvent.X1, start)):
		evt = mock.Mock()
		evt.getButton.return_value = button
		evt.isConsumedByWidgets.return_value = False
		gui.cursor.mousePressed(evt)
		gui.run()
		assert cam.getRotation() == expected
		assert evt.consume.called
