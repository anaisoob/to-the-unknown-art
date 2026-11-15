# ###################################################
# Copyright (C) 2008-2026 The Unknown Horizons Team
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


import glob
import os
import tempfile
from unittest import mock

import horizons.globals
from horizons.savegamemanager import SavegameManager
from tests.game import _dbreader_convert_dummy_objects, game_test, load_session, new_session, settle


def _uh_settings(**values):
	"""Replace the dummy fife with one that knows these UH settings (floats, as from the sliders)."""
	fife = mock.Mock()
	fife.get_uh_setting.side_effect = lambda name: values[name]
	return mock.patch.object(horizons.globals, 'fife', fife)


def _no_screenshot():
	"""The savegame screenshot needs a real GUI."""
	return mock.patch.object(SavegameManager, '_write_screenshot')


def _autosaves(directory):
	return sorted(glob.glob(os.path.join(directory, '*.' + SavegameManager.savegame_extension)))


@game_test(manual_session=True)
def test_autosave_writes_loadable_savegame():
	s, p = new_session()
	settlement, island = settle(s)
	s.run(seconds=10)
	with tempfile.TemporaryDirectory() as directory:
		with mock.patch.object(SavegameManager, 'autosave_dir', directory), \
		     _uh_settings(AutosaveMaxCount=10.0), _dbreader_convert_dummy_objects(), _no_screenshot(), \
		     mock.patch.object(s, 'ingame_gui') as ingame_gui:
			s.autosave()

		files = _autosaves(directory)
		assert len(files) == 1
		assert os.path.basename(files[0]).startswith(SavegameManager.autosave_basename)
		ingame_gui.message_widget.add.assert_called_once_with('AUTOSAVE')

		warehouse_pos = settlement.warehouse.position
		s.end()
		loaded = load_session(files[0])
		try:
			assert len(loaded.world.player.settlements) == 1
			assert loaded.world.player.settlements[0].warehouse.position == warehouse_pos
		finally:
			loaded.end(remove_savegame=False)


@game_test()
def test_autosave_keeps_only_the_newest(s, p):
	with tempfile.TemporaryDirectory() as directory, \
	     mock.patch.object(SavegameManager, 'autosave_dir', directory), \
	     _uh_settings(AutosaveMaxCount=3.0), _dbreader_convert_dummy_objects(), _no_screenshot():
		names = [f'autosave-2026-01-0{day}--12-00-00' for day in range(1, 6)]
		for name in names:
			path = SavegameManager.filename.format(directory=directory, name=name)
			with mock.patch.object(SavegameManager, 'create_autosave_filename', return_value=path):
				s.autosave()

		kept = [os.path.basename(f) for f in _autosaves(directory)]
		assert kept == [f'{name}.{SavegameManager.savegame_extension}' for name in names[-3:]]


@game_test()
def test_autosave_failure_does_not_ask_for_a_name(s, p):
	"""A failing autosave reports once and never opens the 'save as' dialog."""
	missing_dir = os.path.join(tempfile.gettempdir(), 'uh-does-not-exist', 'autosave')
	with mock.patch.object(SavegameManager, 'autosave_dir', missing_dir), \
	     mock.patch.object(s, 'save') as save_dialog, \
	     mock.patch.object(s, 'ingame_gui') as ingame_gui:
		s.autosave()
		s.autosave()

	save_dialog.assert_not_called()
	ingame_gui.open_error_popup.assert_called_once()
	ingame_gui.message_widget.add.assert_not_called()


@game_test()
def test_paused_autosave_has_no_side_effects_and_resumes(s, p):
	with mock.patch.object(s, '_do_save', return_value=True) as save, \
	     mock.patch.object(s, 'ingame_gui') as gui, \
	     mock.patch.object(SavegameManager, 'create_autosave_filename', return_value='test.sqlite') as filename, \
	     mock.patch.object(SavegameManager, 'delete_dispensable_savegames') as cleanup:
		s.speed_pause()
		s.speed_pause()  # stacked dialogs keep the game paused
		s.autosave()
		s.speed_unpause()
		s.autosave()
		save.assert_not_called()
		filename.assert_not_called()
		cleanup.assert_not_called()
		gui.message_widget.add.assert_not_called()
		gui.open_error_popup.assert_not_called()

		s.speed_unpause()
		s.autosave()
		save.assert_called_once_with('test.sqlite', interactive=False)
		cleanup.assert_called_once_with(autosaves=True)
		gui.message_widget.add.assert_called_once_with('AUTOSAVE')


def test_paused_editor_autosave_does_not_write_map():
	from horizons.editor.session import EditorSession

	session = mock.Mock()
	session.speed_is_paused.return_value = True
	EditorSession.autosave(session)
	session.world_editor.save_map.assert_not_called()
	session.ingame_gui.message_widget.add.assert_not_called()


def test_running_editor_autosave_writes_map():
	from horizons.constants import PATHS
	from horizons.editor.session import EditorSession

	session = mock.Mock()
	session.speed_is_paused.return_value = False
	session.world_editor.save_map.return_value = True
	EditorSession.autosave(session)
	session.world_editor.save_map.assert_called_once_with(PATHS.USER_MAPS_DIR, 'autosave')
	session.ingame_gui.message_widget.add.assert_called_once_with('AUTOSAVE')
