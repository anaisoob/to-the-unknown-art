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

import re
import textwrap
import time

from fife import fife
from fife.extensions.pychan.widgets import ABox, HBox, Icon, Label

import horizons.globals
from horizons.extscheduler import ExtScheduler
from horizons.gui.util import get_res_icon_path
from horizons.gui.widgets.textbox import create_box_layers, size_box_layers


def wrap_paragraphs(text, width):
	"""Wrap each paragraph (separated by a newline, a literal \\n or [br]) on its own."""
	paragraphs = re.split(r'\\n|\n|\[br\]', text)
	return '\n'.join(textwrap.fill(p, width) if p.strip() else '' for p in paragraphs)


class _Tooltip:
	"""Base class for pychan widgets overloaded with tooltip functionality"""

	# Character count after which we start new line.
	CHARS_PER_LINE = 30
	# Look: a light box like the dialog cards (see textbox.py), sized to its text.
	PADDING = (12, 7)  # from the outer edge to the text
	FONT = 'tooltip'
	# Find and replace horribly complicated elements that allow simple icons.
	icon_regexp = re.compile(r'\[\[Buildmenu((?: \d+\:\d+)+)\]\]')

	def init_tooltip(self):
		# the widget's parent's parent's ..... until the topmost
		self.topmost_widget = None
		self.gui = None
		self.bg = None
		self.label = None
		self.mapEvents({
			self.name + '/mouseEntered/tooltip': self.position_tooltip,
			self.name + '/mouseExited/tooltip': self.hide_tooltip,
			# Below causes frequent Segmentation Faults due to too many
			# self.position_tooltip() calls.
			# self.name + '/mouseMoved/tooltip' : self.position_tooltip,

			# TIP: the mousePressed event is especially useful when such as click
			# will trigger this tooltip's parent widget to be hidden (or destroyed),
			# which hides this tooltip first before hides the parent widget.
			# Otherwise the tooltip will show forever.
			self.name + '/mousePressed/tooltip': self.hide_tooltip,

			# TODO: not sure if below are useful or not
			# self.name + '/mouseReleased/tooltip' : self.position_tooltip,
			self.name + '/mouseDragged/tooltip': self.hide_tooltip
			})
		self.tooltip_shown = False
		self.cooldown = time.time()		# initial timer value

	def __init_gui(self):
		self.gui = ABox()
		self._layers = create_box_layers()
		self.bg = self._layers[1]  # the outer edge of the box
		self.label = Label(position=self.PADDING, font=self.FONT)
		self._icons = None
		self.gui.addChildren(*self._layers)
		self.gui.addChild(self.label)

	def _wrap(self, text):
		return wrap_paragraphs(text, self.CHARS_PER_LINE)

	def position_tooltip(self, event):
		"""Calculates a nice position for the tooltip.
		@param event: mouse event from fife or tuple screenpoint
		"""
		if not self.helptext:
			return

		# TODO: think about nicer way of handling the polymorphism here,
		# e.g. a position_tooltip_event and a position_tooltip_tuple
		where = event # fife forces this to be called event, but here it can also be a tuple
		if isinstance(where, tuple):
			x, y = where
		else:
			if where.getButton() == fife.MouseEvent.MIDDLE:
				return

			x, y = where.getX(), where.getY()

		if self.gui is None:
			self.__init_gui()

		widget_position = self.getAbsolutePos()

		# Sometimes, we get invalid events from pychan, it is probably related to changing the
		# gui when the mouse hovers on gui elements.
		# Random tests have given evidence to believe that pychan indicates invalid events
		# by setting the top container's position to 0, 0.
		# Since this position is currently unused, it can serve as invalid flag,
		# and dropping these events seems to lead to the desired placements
		def get_top(w):
			return get_top(w.parent) if w.parent else w
		top_pos = get_top(self).position
		if top_pos == (0, 0):
			return

		if not self.tooltip_shown:
			self.show_tooltip()
			#ExtScheduler().add_new_object(self.show_tooltip, self, run_in=0.3, loops=0)
			self.tooltip_shown = True

		screen_width, screen_height = horizons.globals.fife.get_screen_size()

		if not isinstance(self, Icon):
			# exclude building statusicons (eg low productivity) and minimap

			# If the a button spawn a tooltip and the cursor hovers over that
			# tooltip the tooltip will disappear and the button becomes
			# unclickable. (see issue #2776: https://git.io/vxRrn)
			# This is a workaround for that problem, by making tooltips for
			# buttons always display below the button.
			# There is a small chance that it still happens if you move the
			# cursor very fast, but that seems unlikely to be such a major
			# problem as it used to be.
			# The underlying problem is that the cursor can not be repositioned
			# on every mousemove because that causes frequent segfaults.
			# If that problem would be fixed this workaround wouldn't be
			# necessary anymore.

			ypos = widget_position[1] + self.height + 10

			xpos = int(widget_position[0])
			xpos = min(xpos, screen_width - self.gui.size[0] - 5)

		else:

			ypos = widget_position[1] + y + 5
			offset = x + 10
			if (widget_position[0] + self.gui.size[0] + offset) > screen_width:
				# right screen edge, position to the left of cursor instead
				offset = x - self.gui.size[0] - 5
			xpos = widget_position[0] + offset

		# keep the whole box on the screen
		if ypos + self.gui.size[1] > screen_height - 5:
			ypos = max(5, screen_height - self.gui.size[1] - 5)
		self.gui.x = max(5, xpos)
		self.gui.y = ypos

	def show_tooltip(self):
		if not self.helptext:
			return
		if self.gui is None:
			self.__init_gui()

		# Compare and reset timer value if difference from current time shorter than X sec.
		if (time.time() - self.cooldown) < .1:
			return
		else:
			self.cooldown = time.time()

		#HACK: support icons in build menu
		# Code below exists for the sole purpose of build menu tooltips showing
		# resource icons. Even supporting that is a pain (as you will see),
		# so if you think you need icons in other tooltips, maybe reconsider.
		# [These unicode() calls brought to you by status icon tooltip code.]
		buildmenu_icons = self.icon_regexp.findall(str(self.helptext))
		# Remove the weird stuff before displaying text.
		replaced = self.icon_regexp.sub('', str(self.helptext))
		if self._icons is not None:
			# the icon row of the previous show
			self.gui.removeChild(self._icons)
			self._icons = None
		# Specification looks like [[Buildmenu 1:250 4:2 6:2]]
		if buildmenu_icons:
			hbox = HBox(position=self.PADDING, padding=0)
			for spec in buildmenu_icons[0].split():
				(res_id, amount) = spec.split(':')
				label = Label(text=amount + '  ', font=self.FONT)
				icon = Icon(image=get_res_icon_path(int(res_id)), size=(16, 16),
				            scale=True)
				hbox.addChildren(icon, label)
			hbox.adaptLayout()
			# Now display the 16x16px "required resources" icons in the first line.
			self.gui.addChild(hbox)
			self._icons = hbox

		tooltip = self._wrap(replaced.strip())
		# To display build menu icons, we need another empty (first) line.
		self.label.text = bool(buildmenu_icons) * '\n' + tooltip
		# the layout of a hidden widget does not run: measured hidden, the label
		# would keep the size of the previous text (e.g. status icons on the map,
		# whose tooltip is hidden between two houses)
		self.gui.show()
		self.label.adaptLayout()

		# size the box to the text (and icon row)
		width, height = self.label.size
		if self._icons is not None:
			width = max(width, self._icons.size[0])
		width += 2 * self.PADDING[0]
		height += 2 * self.PADDING[1]
		self.gui.size = size_box_layers(self._layers, width, height)
		self.gui.show()

		# NOTE: the below code in this method is a hack to resolve #2227
		# cannot find a better way to fix it, cause in fife.pychan, it seems
		# if a widget gets hidden or removed, the children of that widget are not
		# hidden or removed properly (at least in Python code)

		# update topmost_widget every time the tooltip is shown
		# this is to dismiss the tooltip later, see _check_hover_alive
		target_widget = self
		while target_widget:
			self.topmost_widget = target_widget
			target_widget = target_widget.parent

		# add an event to constantly check whether the hovered widget is still there
		# if this is no longer there, dismiss the tooltip widget
		ExtScheduler().add_new_object(self._check_hover_alive, self, run_in=0.5, loops=-1)

	def _check_hover_alive(self):
		target_widget = self
		# traverse the widget chain again
		while target_widget:
			# none of ancestors of this widget gets removed,
			# just do nothing and let the tooltip shown
			if target_widget == self.topmost_widget:
				return
			# one ancestor of this widget is hidden
			if not target_widget.isVisible():
				self.hide_tooltip()
				return
			target_widget = target_widget.parent

		# if it comes to here, meaning one ancestor of this widget is removed
		self.hide_tooltip()

	def hide_tooltip(self, event=None):
		if self.gui is not None:
			self.gui.hide()
		# tooltip is hidden, no need to check any more
		ExtScheduler().rem_call(self, self._check_hover_alive)
		self.topmost_widget = None
		self.tooltip_shown = False
