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

from horizons.constants import RES
from horizons.gui.util import capitalize_first
from tests.gui import gui_test


@gui_test(use_dev_map=True, timeout=120)
def test_message_box_fits_text(gui):
	"""The message text next to the icons on the left is boxed around its text."""
	widget = gui.session.ingame_gui.message_widget
	db = gui.session.db
	for message_dict in ({'resource': db.get_res_name(RES.GOLD)},
	                     {'resource': 'a rather long resource name to force several lines'}):
		widget.add('NEED_MORE_RES', message_dict=message_dict, play_sound=False)
		gui.run()
		label = widget.text_widget.findChild(name='text')
		box = widget.text_widget.findChild(name='msg_box')
		pad_x, pad_y = widget.TEXT_PADDING
		assert label.text.startswith('You need more')
		assert box.size[0] + 2 >= label.size[0] + 2 * pad_x
		assert box.size[1] + 2 >= label.size[1] + 2 * pad_y
		assert widget.text_widget.size == widget.text_widget.findChild(name='msg_edge').size


def test_capitalize_first():
	assert capitalize_first('iron ingots') == 'Iron ingots'
	assert capitalize_first('') == ''
	assert capitalize_first('Žito') == 'Žito'
	assert capitalize_first('čelik') == 'Čelik'
