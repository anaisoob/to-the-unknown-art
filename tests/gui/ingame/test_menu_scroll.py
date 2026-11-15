"""Real wheel input scrolls in-game Help without reaching the camera."""

import ctypes
import os
from pathlib import Path

import horizons.globals
from tests.gui import gui_test


class _Wheel(ctypes.Structure):
	_fields_ = [
		('type', ctypes.c_uint32), ('reserved', ctypes.c_uint32),
		('timestamp', ctypes.c_uint64), ('window_id', ctypes.c_uint32),
		('which', ctypes.c_uint32), ('x', ctypes.c_float), ('y', ctypes.c_float),
		('direction', ctypes.c_uint32), ('mouse_x', ctypes.c_float),
		('mouse_y', ctypes.c_float), ('integer_x', ctypes.c_int32),
		('integer_y', ctypes.c_int32),
	]


class _Event(ctypes.Union):
	_fields_ = [('wheel', _Wheel), ('padding', ctypes.c_uint8 * 128)]


def _frames(gui):
	for _ in range(10):
		gui.run()


def _wheel(gui, x, y, amount):
	# Go through SDL so PyChan and the game's listeners receive the same input.
	lib = ctypes.CDLL('libfifengine.so')
	lib.SDL_WarpMouseInWindow.argtypes = [ctypes.c_void_p, ctypes.c_float, ctypes.c_float]
	lib.SDL_WarpMouseInWindow.restype = None
	lib.SDL_GetMouseFocus.restype = ctypes.c_void_p
	lib.SDL_GetWindowID.argtypes = [ctypes.c_void_p]
	lib.SDL_GetWindowID.restype = ctypes.c_uint32
	lib.SDL_PushEvent.argtypes = [ctypes.c_void_p]
	lib.SDL_PushEvent.restype = ctypes.c_bool
	lib.SDL_WarpMouseInWindow(None, x, y)
	_frames(gui)
	event = _Event()
	event.wheel.type = 0x403  # SDL_EVENT_MOUSE_WHEEL (SDL 3)
	event.wheel.window_id = lib.SDL_GetWindowID(lib.SDL_GetMouseFocus())
	event.wheel.y = event.wheel.integer_y = amount
	event.wheel.mouse_x, event.wheel.mouse_y = x, y
	assert lib.SDL_PushEvent(ctypes.byref(event))
	_frames(gui)


@gui_test(use_dev_map=True, timeout=60)
def test_help_wheel_scroll_keeps_camera_zoom(gui):
	session = gui.session
	session.view.zoom = 1.0
	session.ingame_gui.toggle_help()
	_frames(gui)
	box = session.ingame_gui.help_dialog.widget.findChild(name='help_box')
	x, y = box.real_widget.getAbsolutePosition()
	zoom = session.view.cam.getZoom()
	assert box.vertical_scroll_amount == 0

	_wheel(gui, x + 100, y + 100, -1)
	assert box.vertical_scroll_amount > 0, 'Help must actually scroll'
	assert session.view.cam.getZoom() == zoom, 'Help scroll leaked into the camera'
	_wheel(gui, x + 100, y + 100, 1)
	assert box.vertical_scroll_amount == 0
	assert session.view.cam.getZoom() == zoom

	# Scroll boundaries and non-scrollable menu areas must not expose the map.
	_wheel(gui, x + 100, y + 100, 1)
	assert session.view.cam.getZoom() == zoom
	_wheel(gui, x + 100, y - 20, -1)
	assert session.view.cam.getZoom() == zoom

	shot = os.environ.get('UH_SCROLL_SCREENSHOT')
	if shot:
		Path(shot).parent.mkdir(parents=True, exist_ok=True)
		horizons.globals.fife.engine.getRenderBackend().captureScreen(shot)

	session.ingame_gui.windows.close()
	_frames(gui)
	width, height = horizons.globals.fife.get_screen_size()
	_wheel(gui, width // 2, height // 2, 1)
	assert session.view.cam.getZoom() > zoom, 'map zoom must work after closing Help'
	_wheel(gui, width // 2, height // 2, -1)
	assert abs(session.view.cam.getZoom() - zoom) < 0.000001


@gui_test(timeout=60)
def test_wheel_event_ownership(gui):
	from unittest import mock

	from horizons.gui.mousetools.navigationtool import NavigationTool

	for method, zoom in ((NavigationTool.mouseWheelMovedUp, 'zoom_in'),
	                     (NavigationTool.mouseWheelMovedDown, 'zoom_out')):
		for widget_event, window_open in ((True, False), (False, True), (True, True)):
			tool = mock.Mock()
			tool.session.ingame_gui.windows.visible = window_open
			event = mock.Mock()
			event.isConsumedByWidgets.return_value = widget_event
			method(tool, event)
			getattr(tool.session.view, zoom).assert_not_called()
			event.consume.assert_not_called()
		for track_cursor in (True, False):
			tool = mock.Mock()
			tool.session.ingame_gui.windows.visible = False
			event = mock.Mock()
			event.isConsumedByWidgets.return_value = False
			with mock.patch.object(horizons.globals, 'fife') as fife:
				fife.get_uh_setting.return_value = track_cursor
				method(tool, event)
				getattr(tool.session.view, zoom).assert_called_once_with(track_cursor)
				fife.get_uh_setting.assert_called_once_with('CursorCenteredZoom')
			event.consume.assert_called_once_with()
