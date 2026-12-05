"""The ingame dialog cards and the logbook follow the menu theme; the HUD does not."""

import horizons.globals
from tests.gui import gui_test


def _set_theme(theme):
	from horizons.gui.style import refresh_menu_theme
	horizons.globals.fife.set_uh_setting('MenuTheme', theme)
	refresh_menu_theme()


def _fonts(widget):
	fonts = set()
	widget.deepApply(lambda child: fonts.add(child.font))
	return fonts


@gui_test(use_dev_map=True, timeout=120, cleanup_userdir=True)
def test_logbook_and_quit_dialog_follow_the_theme(gui):
	_set_theme('dark')
	gui.trigger('mainhud/logbook')
	assert gui.find('menu_book')._menu_card_dark
	assert 'dark_default' in _fonts(gui.find('custom_widgets_left'))
	gui.trigger('captains_log/statistics_left')
	assert 'dark_default' in _fonts(gui.session.ingame_gui.players_overview._gui)
	gui.trigger('captains_log/okButton')

	gui.trigger('mainhud/gameMenuButton')

	def dialog():
		window = gui.find('quit_session_window')
		assert window._menu_card_dark
		assert window.findChild(name='popup_message').font == 'dark_default'
		gui.trigger('quit_session_window/cancelButton')

	with gui.handler(dialog):
		gui.trigger('menu/quit')

	_set_theme('light')
	assert not gui.session.ingame_gui.logbook.get_widget().findChild(name='menu_book')._menu_card_dark


@gui_test(use_dev_map=True, timeout=60)
def test_the_hud_keeps_its_fonts_in_the_dark_theme(gui):
	_set_theme('dark')
	gui.press_key(gui.Key.B)
	for widget in horizons.globals.fife.pychan.manager.allTopHierachyWidgets:
		if widget.isVisible():
			assert not any(font.startswith('dark_') for font in _fonts(widget))
