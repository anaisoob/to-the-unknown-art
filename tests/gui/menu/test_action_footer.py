"""Window actions keep the same alignment and work after optional actions disappear."""

import os
from pathlib import Path

import horizons.globals
import horizons.main
from horizons.gui.style import preview_menu_theme
from horizons.gui.widgets.imagebutton import ActionButton
from tests.gui import gui_test
from tests.gui.menu.test_saveload import _copy_savegame


def _capture(gui, name, theme):
	for _ in range(10):
		gui.run()
	directory = os.environ.get('UH_FOOTER_SCREENSHOTS')
	if directory:
		path = Path(directory) / theme
		path.mkdir(parents=True, exist_ok=True)
		horizons.globals.fife.engine.getRenderBackend().captureScreen(str(path / (name + '.png')))


def _assert_footer(gui, name, count):
	root = gui.find(name)
	footer = root.findChild(name='menu_footer')
	rx, ry = root.real_widget.getAbsolutePosition()
	fx, fy = footer.real_widget.getAbsolutePosition()
	assert fx - rx == 32, (name, fx, rx, root.padding, root.border_size, footer.position, footer.padding)
	assert ry + root.height - fy - footer.height == 32
	assert rx + root.width - fx - footer.width == 32

	primary = footer.findChild(name='primary_actions')
	visible = [child for child in primary.children if child.real_widget.isSetVisible()]
	assert len(visible) == count
	last = visible[-1]
	last_x, _last_y = last.real_widget.getAbsolutePosition()
	assert last_x + last.width == fx + footer.width
	for child in visible:
		if isinstance(child, ActionButton):
			x, y = child.real_widget.getAbsolutePosition()
			assert y == fy
			assert child.size == (34, 40)
	for left, right in zip(visible, visible[1:], strict=False):
		lx, _ly = left.real_widget.getAbsolutePosition()
		rx, _ry = right.real_widget.getAbsolutePosition()
		assert rx - lx - left.width == 12

	secondary = footer.findChild(name='secondary_actions')
	if secondary:
		first = secondary.children[0]
		sx, sy = first.real_widget.getAbsolutePosition()
		assert sx == fx and sy == fy
		px, _py = visible[0].real_widget.getAbsolutePosition()
		assert sx + first.width + 12 <= px
	return fy


@gui_test(timeout=90)
def test_menu_footer_alignment_and_optional_actions(gui):
	_copy_savegame()
	for theme in ('light', 'dark'):
		horizons.globals.fife.set_uh_setting('MenuTheme', theme)
		preview_menu_theme(None)
		gui.trigger('menu/settings_label')
		_assert_footer(gui, 'settings_window', 2)
		_capture(gui, '01-settings', theme)
		def reset_popup():
			_assert_footer(gui, 'popup_window', 2)
			gui.trigger('popup_window/cancelButton')
		with gui.handler(reset_popup):
			gui.trigger('settings_window/defaultButton')
		gui.trigger('settings_window/cancelButton')

		for entry, root, count in (
			('single_label', 'singleplayermenu', 2),
			('editor_label', 'editor_start_menu', 2),
			('help_label', 'help_window', 1),
			('credits_label', 'credits_window', 1),
		):
			gui.trigger('menu/' + entry)
			fy = _assert_footer(gui, root, count)
			if root == 'help_window':
				box = gui.find('help_box')
				_bx, by = box.real_widget.getAbsolutePosition()
				assert by + box.height <= fy - 8
			_capture(gui, root, theme)
			gui.press_key(gui.Key.ESCAPE)

		def load_dialog(theme=theme):
			gui.find('savegamelist').select('boatbuilder')
			_assert_footer(gui, 'load_game_window', 2)
			_capture(gui, '02-load-game', theme)
			gui.trigger('load_game_window/cancelButton')
		with gui.handler(load_dialog):
			gui.trigger('menu/load_label')

		for size in range(3):
			def popup(size=size, theme=theme):
				fy = _assert_footer(gui, 'popup_window', 2)
				message = gui.find('popup_message')
				_mx, my = message.real_widget.getAbsolutePosition()
				assert my + message.height <= fy - 8
				_capture(gui, '03-popup-' + str(size), theme)
				gui.trigger('popup_window/cancelButton')
			with gui.handler(popup):
				assert not horizons.main.gui.windows.open_popup('Discard changes', 'Discard these changes?', show_cancel_button=True, size=size)

		def notice(theme=theme):
			_assert_footer(gui, 'popup_window', 1)
			_capture(gui, '04-notice', theme)
			gui.trigger('popup_window/okButton')
		with gui.handler(notice):
			assert horizons.main.gui.windows.open_popup('Notice', 'Only one action is available.')


@gui_test(timeout=60)
def test_ready_label_keeps_actions_aligned_when_it_changes(gui):
	from unittest import mock

	from horizons.gui.modules.multiplayermenu import GameLobby
	from horizons.gui.util import load_uh_widget

	widget = load_uh_widget('multiplayer_gamelobby.xml')
	widget.show()
	window = mock.Mock(_gui=widget)
	with mock.patch('horizons.gui.modules.multiplayermenu.NetworkInterface') as network:
		for _ in range(2):
			GameLobby._on_ready_button_pressed(window)
			for _ in range(10):
				gui.run()
			_assert_footer(gui, 'multiplayer_gamelobby', 3)
		assert network.return_value.toggle_ready.call_count == 2
	widget.hide()
