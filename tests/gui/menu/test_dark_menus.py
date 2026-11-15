"""Preview the shared dark menu theme through the actual navigation routes."""

import os
from pathlib import Path
from unittest import mock

import horizons.globals
import horizons.main
from horizons.savegamemanager import SavegameManager
from tests.gui import gui_test
from tests.gui.menu.test_saveload import _copy_savegame


def _capture(gui, name):
	for _ in range(10):
		gui.run()
	directory = os.environ.get('UH_MENU_SCREENSHOTS')
	if directory:
		Path(directory).mkdir(parents=True, exist_ok=True)
		horizons.globals.fife.engine.getRenderBackend().captureScreen(str(Path(directory) / (name + '.png')))


@gui_test(timeout=90)
def test_menu_navigation_preview(gui):
	from horizons.gui.style import refresh_menu_theme
	horizons.globals.fife.set_uh_setting('MenuTheme', os.environ.get('UH_PREVIEW_THEME', 'dark'))
	refresh_menu_theme()
	_capture(gui, '01-main-menu')
	gui.trigger('menu/settings_label')
	_capture(gui, '02-settings-graphics')
	for page, number in (('hotkeys', '03'), ('game', '04'), ('music', '05')):
		# Only one of the two section tabs is visible at a time.
		button = next(gui.find(page + '_settings_' + side) for side in ('left', 'right')
		              if gui.find(page + '_settings_' + side) is not None
		              and gui.find(page + '_settings_' + side).isVisible())
		gui.trigger(button, 'mouseClicked')
		_capture(gui, number + '-settings-' + page)
	gui.trigger('settings_window/cancelButton')

	gui.trigger('menu/single_label')
	_capture(gui, '06-singleplayer-scenario')
	gui.find('free_maps').marked = True
	gui.trigger('singleplayermenu/free_maps')
	gui.find('maplist').select('quattro')
	_capture(gui, '07-singleplayer-free-play')
	gui.find('random').marked = True
	gui.trigger('singleplayermenu/random')
	_capture(gui, '08-singleplayer-random')
	gui.trigger('singleplayermenu/cancel')

	gui.trigger('menu/editor_label')
	_capture(gui, '09-editor')
	gui.trigger('editor_start_menu/load_existing_map')
	_capture(gui, '10-editor-load-map')
	gui.trigger('editor_start_menu/cancel')

	gui.trigger('menu/help_label')
	_capture(gui, '11-help')
	gui.trigger('help_window/okButton')
	gui.trigger('menu/credits_label')
	_capture(gui, '12-credits')
	gui.trigger('credits_window/okButton')

	_copy_savegame()
	def load_dialog():
		gui.find('savegamelist').select('boatbuilder')
		_capture(gui, '13-load-game')
		gui.trigger('load_game_window/cancelButton')
	with gui.handler(load_dialog):
		gui.trigger('menu/load_label')

	def multiplayer_dialog():
		_capture(gui, '14-multiplayer-connect')
		gui.trigger('multiplayer_connect_window/cancelButton')
	with gui.handler(multiplayer_dialog):
		gui.trigger('menu/multi_label')

	def confirm_dialog():
		_capture(gui, '15-confirmation')
		gui.trigger('popup_window/cancelButton')
	with gui.handler(confirm_dialog):
		assert not horizons.main.gui.windows.open_popup('Quit game', 'Are you sure you want to quit?', show_cancel_button=True)
	assert gui.find('menu')


@gui_test(use_dev_map=True, timeout=60)
def test_scheduled_autosave_skips_pause_menu(gui):
	from horizons.extscheduler import ExtScheduler

	session = gui.session
	with mock.patch.object(session, '_do_save', return_value=True) as save, \
	     mock.patch.object(SavegameManager, 'create_autosave_filename', return_value='test.sqlite'), \
	     mock.patch.object(SavegameManager, 'delete_dispensable_savegames'):
		gui.press_key(gui.Key.ESCAPE)
		assert session.speed_is_paused()
		ExtScheduler().add_new_object(session.autosave, session, run_in=0)
		_capture(gui, '16-pause-menu')
		save.assert_not_called()
		gui.press_key(gui.Key.ESCAPE)
		assert not session.speed_is_paused()
		ExtScheduler().add_new_object(session.autosave, session, run_in=0)
		for _ in range(10):
			gui.run()
		save.assert_called_once_with('test.sqlite', interactive=False)
