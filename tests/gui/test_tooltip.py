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
# MERCHANTABILITY OR FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the
# Free Software Foundation, Inc.,
# 51 Franklin St, Fifth Floor, Boston, MA  02110-1301  USA
# ###################################################

from fife.extensions.pychan.widgets import Icon, Label

import horizons.globals
from tests.gui import gui_test


def _show(widget):
	widget.cooldown = 0  # skip the anti-flicker delay
	widget.show_tooltip()


def _box_contains_text(widget):
	pad_x, pad_y = widget.PADDING
	label_w, label_h = widget.label.size
	box_w, box_h = widget.bg.size
	assert box_w >= label_w + 2 * pad_x
	assert box_h >= label_h + 2 * pad_y
	# the widget also holds the shadow
	assert widget.gui.size[0] >= box_w and widget.gui.size[1] >= box_h


@gui_test(timeout=60)
def test_tooltip_box_fits_text(gui):
	"""The tooltip box is sized to its text, also for long words and paragraphs."""
	texts = [
		"Short",
		"A rather long tooltip text that has to be wrapped over several lines to fit.",
		"Ein Donaudampfschifffahrtsgesellschaftskapitän ist zu lang für eine Zeile.",
		r"First paragraph\nSecond paragraph[br]Third",
	]
	for text in texts:
		widget = Label(text="x", helptext=text)
		_show(widget)
		_box_contains_text(widget)
		assert widget.label.text.count('\n') >= text.count(r'\n') + text.count('[br]')
		widget.hide_tooltip()


@gui_test(timeout=60)
def test_tooltip_icon_row_not_duplicated(gui):
	widget = Label(text="x", helptext="[[Buildmenu 1:250 4:2]] Lumberjack Tent: chops down trees")
	_show(widget)
	children = len(widget.gui.children)
	widget.hide_tooltip()
	_show(widget)
	assert len(widget.gui.children) == children
	assert widget.bg.size[0] >= widget._icons.size[0] + 2 * widget.PADDING[0]
	_box_contains_text(widget)
	widget.hide_tooltip()


@gui_test(timeout=60)
def test_tooltip_stays_on_screen(gui):
	"""Status icon tooltips follow the cursor; near the bottom right corner the
	box must still be fully visible."""
	width, height = horizons.globals.fife.get_screen_size()
	icon = Icon(position=(1, 1))  # like the status icon manager's tooltip icon
	icon.helptext = "This building is on fire! A longer text, so that the box is big."
	_show(icon)
	icon.position_tooltip((width - 3, height - 3))
	x, y = icon.gui.position
	w, h = icon.gui.size
	assert 0 <= x and x + w <= width
	assert 0 <= y and y + h <= height
	icon.hide_tooltip()


@gui_test(timeout=60)
def test_reused_tooltip_resizes_to_each_text(gui):
	"""A tooltip widget shown with changing texts (like the status icons on the map:
	"These residents are unhappy.") gets the size of the current text, not of the previous one."""
	one_line = "These residents are unhappy."
	two_lines = "These residents don't have access to a main square."

	def fresh_size(text):
		widget = Icon(position=(1, 1), helptext=text)
		_show(widget)
		size = widget.gui.size
		widget.hide_tooltip()
		return size

	expected = {text: fresh_size(text) for text in (one_line, two_lines)}
	assert expected[two_lines][1] > expected[one_line][1]

	reused = Icon(position=(1, 1))
	for text in (one_line, two_lines, one_line, two_lines):
		reused.helptext = text
		_show(reused)
		_box_contains_text(reused)
		assert reused.gui.size == expected[text], text
		# moving the mouse from one house to the next hides the tooltip in between
		reused.hide_tooltip()
