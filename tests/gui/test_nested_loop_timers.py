# SPDX-License-Identifier: GPL-2.0-or-later

"""A modal dialog opened from a pychan event runs a nested main loop inside FIFE's
TimeManager.update (pychan delivers events through timers). FIFE walked its event list
with iterators; the nested loop added and removed events in the same list, and once the
dialog closed the outer walk went on through freed memory: a segfault (escape in the
load dialog of the pause menu, 2026-11-15). Fixed in development/fife-patches (0014)."""

from fife.extensions import fife_timer

import horizons.globals
from tests.gui import gui_test


@gui_test(timeout=60)
def test_a_nested_loop_inside_a_timer_callback_survives(gui):
	engine = horizons.globals.fife
	keep = []
	done = []

	def nested_loop():
		# what a modal dialog does: new timers (the list grows and moves), and a loop
		# of its own until it is closed
		for _ in range(4000):
			timer = fife_timer.Timer(delay=10, repeat=1, callback=lambda: None)
			timer.start()
			keep.append(timer)
		closer = fife_timer.Timer(delay=300, repeat=1, callback=lambda: engine.breakLoop(None))
		closer.start()
		keep.append(closer)
		engine.loop()
		done.append(True)

	for _ in range(5): # the walk through freed memory does not crash every time
		outer = fife_timer.Timer(delay=10, repeat=1, callback=nested_loop)
		outer.start()
		keep.append(outer)
		# more live events before it in the list, walked after the nested loop
		for _ in range(50):
			timer = fife_timer.Timer(delay=10, repeat=0, callback=lambda: None)
			timer.start()
			keep.append(timer)
		gui.run(1)
	assert len(done) == 5
