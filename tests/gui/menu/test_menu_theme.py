"""Changing the persisted menu palette and keeping multiplayer controls inside their panel."""

import os
from pathlib import Path

import horizons.globals
import horizons.main
from horizons.constants import SETTINGS
from horizons.engine.settings import Settings
from horizons.gui.style import current_menu_theme, preview_menu_theme
from tests.gui import gui_test


def _frames(gui):
	for _ in range(10):
		gui.run()


def _capture(gui, name):
	_frames(gui)
	directory = os.environ.get('UH_THEME_SCREENSHOTS')
	if directory:
		Path(directory).mkdir(parents=True, exist_ok=True)
		horizons.globals.fife.engine.getRenderBackend().captureScreen(str(Path(directory) / (name + '.png')))


def _saved_theme():
	settings = horizons.globals.fife._setting
	fresh = Settings(settings._settings_file, settings._settings_template_file)
	return fresh.get(SETTINGS.UH_MODULE, 'MenuTheme')


@gui_test(timeout=90)
def test_theme_defaults_preview_cancel_and_persist(gui):
	assert current_menu_theme() == 'light'
	gui.trigger('menu/settings_label')
	assert gui.find('menu_theme').items == ['Light', 'Dark']
	assert gui.find('menu_theme').getData() == 0
	_capture(gui, '01-settings-light-default')

	gui.find('menu_theme').select('Dark')
	assert current_menu_theme() == 'dark'
	assert horizons.globals.fife.get_uh_setting('MenuTheme') == 'light'
	assert gui.find('screen_resolution_label').font == 'dark_default'
	_capture(gui, '02-settings-dark-preview')
	gui.trigger('settings_window/cancelButton')
	assert current_menu_theme() == 'light'

	gui.trigger('menu/settings_label')
	assert gui.find('menu_theme').getData() == 0
	assert gui.find('screen_resolution_label').font == 'light_default'
	gui.find('menu_theme').select('Dark')
	gui.trigger('settings_window/okButton')
	assert current_menu_theme() == 'dark'
	assert _saved_theme() == 'dark'

	# Existing settings files without the new preference fall back to light.
	import tempfile
	from xml.etree import ElementTree
	settings = horizons.globals.fife._setting
	tree = ElementTree.parse(settings._settings_file)
	module = tree.find(".//Module[@name='unknownhorizons']")
	module.remove(module.find("Setting[@name='MenuTheme']"))
	with tempfile.NamedTemporaryFile(suffix='.xml') as legacy:
		tree.write(legacy.name)
		loaded = Settings(legacy.name, settings._settings_template_file)
		assert loaded.get(SETTINGS.UH_MODULE, 'MenuTheme') == 'light'

	gui.trigger('menu/settings_label')
	assert gui.find('menu_theme').getData() == 1
	gui.find('menu_theme').select('Light')
	assert current_menu_theme() == 'light'
	gui.press_key(gui.Key.ESCAPE)
	assert current_menu_theme() == 'dark'
	assert _saved_theme() == 'dark'

	# Cached dialogs also change palette when the preference changes.
	gui.trigger('menu/help_label')
	assert gui.find('help_window/headline').font == 'dark_headline'
	gui.trigger('help_window/okButton')
	gui.trigger('menu/settings_label')
	gui.find('menu_theme').select('Light')
	gui.trigger('settings_window/okButton')
	assert _saved_theme() == 'light'
	gui.trigger('menu/help_label')
	assert gui.find('help_window/headline').font == 'headline'
	gui.trigger('help_window/okButton')


@gui_test(timeout=60)
def test_multiplayer_fields_fit_in_both_themes(gui):
	def dialog():
		field = gui.find('server_address')
		field.write('192.168.100.123:2002')
		for theme in ('light', 'dark', 'light'):
			preview_menu_theme(theme)
			_frames(gui)
			for name in ('server_address', 'join', 'host'):
				child = gui.find('multiplayer_connect_window/' + name)
				parent = child.parent
				x, y = child.real_widget.getAbsolutePosition()
				px, py = parent.real_widget.getAbsolutePosition()
				padding = parent.padding
				assert x >= px + padding[3], (theme, name, x, px, child.position, padding)
				assert x + child.width + child.border_size <= px + parent.width - padding[1], (theme, name, x, child.width, parent.width, padding)
				assert y + child.height <= py + parent.height
			assert field.text == '192.168.100.123:2002'
			_capture(gui, '03-multiplayer-' + theme)
		gui.trigger('multiplayer_connect_window/cancelButton')
	with gui.handler(dialog):
		gui.trigger('menu/multi_label')
	preview_menu_theme(None)


@gui_test(timeout=60)
def test_action_buttons_keep_disabled_state_when_switching_theme(gui):
	from horizons.gui.style import refresh_menu_theme
	from horizons.gui.widgets.imagebutton import OkButton

	button = OkButton()
	button.set_inactive()
	for theme in ('dark', 'light'):
		preview_menu_theme(theme)
		assert not button.is_active
		assert '/actions/' + theme + '/ok_bw.png' in button._prop_upimage['source']
	button.set_active()
	assert button.is_active
	assert '/actions/light/ok.png' in button._prop_upimage['source']
	button.hide()
	preview_menu_theme(None)
	refresh_menu_theme()


@gui_test(timeout=60)
def test_confirmation_actions_in_both_themes(gui):
	import ctypes

	lib = ctypes.CDLL('libfifengine.so')
	lib.SDL_WarpMouseInWindow.argtypes = [ctypes.c_void_p, ctypes.c_float, ctypes.c_float]
	lib.SDL_WarpMouseInWindow.restype = None

	for theme in ('light', 'dark'):
		preview_menu_theme(theme)
		def popup(theme=theme):
			button = gui.find('popup_window/okButton')
			x, y = button.real_widget.getAbsolutePosition()
			lib.SDL_WarpMouseInWindow(None, 20, 500)
			_capture(gui, '04-confirmation-' + theme)
			lib.SDL_WarpMouseInWindow(None, x + 17, y + 20)
			_capture(gui, '05-confirmation-hover-' + theme)
			gui.trigger('popup_window/cancelButton')
		with gui.handler(popup):
			assert not horizons.main.gui.windows.open_popup('Discard changes', 'Discard these changes?', show_cancel_button=True)
	preview_menu_theme(None)


@gui_test(timeout=60)
def test_cancelling_the_reset_keeps_the_changes(gui):
	gui.trigger('menu/settings_label')
	gui.find('menu_theme').select('Dark')
	assert current_menu_theme() == 'dark'

	def cancel_reset():
		gui.trigger('popup_window/cancelButton')

	with gui.handler(cancel_reset):
		gui.trigger('settings_window/defaultButton')
	assert gui.find('menu_theme').getData() == 1
	assert current_menu_theme() == 'dark'
	gui.trigger('settings_window/okButton')
	assert _saved_theme() == 'dark'
