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

import os
import tempfile
from unittest import mock

import yaml

import horizons.globals
from horizons.savegamemanager import SavegameManager
from tests.gui import gui_test


@gui_test()
def test_show_menu(gui):
	"""Test that the singleplayer page shows up and closes correctly."""
	gui.trigger('menu/single_label')
	gui.trigger('singleplayermenu/cancel')


def _start_game(gui):
	"""Starts the game from the menu and returns the game options used."""
	with mock.patch('horizons.main.start_singleplayer') as start_mock:
		gui.trigger('singleplayermenu/okay')

		return start_mock.call_args[0][0]


@gui_test()
def test_start_scenario(gui):
	"""Test starting a scenario."""
	gui.trigger('menu/single_label')
	gui.trigger('singleplayermenu/scenario')

	# trigger update of scenario infos
	gui.find('maplist').select('Tutorial 1: Basics')
	gui.find('uni_langlist').select('English')

	options = _start_game(gui)
	assert options.is_scenario
	assert options.game_identifier.endswith('tutorial_en.yaml')


@gui_test()
def test_scenario_names(gui):
	"""Players see names, not file names; the tutorials come first, in order."""
	gui.trigger('menu/single_label')
	gui.trigger('singleplayermenu/scenario')
	names = list(gui.find('maplist').items)
	assert names[:2] == ['Tutorial 1: Basics', 'Tutorial 2: At sea']
	assert 'The Unknown' in names
	assert not any('_' in name for name in names)

	gui.find('maplist').select('Tutorial 2: At sea')
	gui.find('uni_langlist').select('English')
	options = _start_game(gui)
	assert options.game_identifier.endswith('tutorial_at_sea_en.yaml')


@gui_test()
def test_start_random_map(gui):
	"""Test starting a new random map."""
	gui.trigger('menu/single_label')
	gui.trigger('singleplayermenu/random')

	# disable pirates and disasters
	gui.trigger('singleplayermenu/lbl_pirates')
	gui.trigger('singleplayermenu/lbl_disasters')

	gui.find('ai_players').select('3')
	gui.find('resource_density_slider').slide(2.0)

	options = _start_game(gui)
	assert not options.is_scenario
	assert not options.pirate_enabled
	assert not options.disasters_enabled
	assert options.trader_enabled
	assert options.ai_players == 3
	assert options.natural_resource_multiplier == 2


@gui_test()
def test_start_map(gui):
	"""Test starting an existing map."""
	gui.trigger('menu/single_label')
	gui.trigger('singleplayermenu/free_maps')

	# trigger update of map info
	gui.find('maplist').select('quattro')

	gui.find('ai_players').select('1')

	# disable pirates and trader
	gui.trigger('singleplayermenu/lbl_pirates')
	gui.trigger('singleplayermenu/lbl_free_trader')

	options = _start_game(gui)
	assert options.game_identifier.endswith('quattro.sqlite')
	assert not options.is_scenario
	assert not options.pirate_enabled
	assert not options.trader_enabled
	assert options.disasters_enabled
	assert options.ai_players == 1


@gui_test()
def test_map_selection_fits_the_ai_players_to_the_map(gui):
	"""A map brings as many AI players as it is made for and warns about more."""
	gui.trigger('menu/single_label')
	gui.trigger('singleplayermenu/free_maps')
	warning = gui.find('too_many_players_lbl')

	gui.find('maplist').select('quattro')
	assert gui.find('ai_players').selected == 3
	assert warning.text == ""

	# singularity has room for one settlement only
	gui.find('maplist').select('singularity40')
	assert gui.find('ai_players').selected == 0
	assert warning.text == ""

	gui.find('ai_players').select('2')
	assert '3' in warning.text

	shot = os.environ.get('UH_TEST_SCREENSHOT')
	if shot:
		gui.run(5)
		horizons.globals.fife.engine.getRenderBackend().captureScreen(shot)

	options = _start_game(gui)
	assert options.ai_players == 2


@gui_test()
def test_scenario_selection_extra_information(gui):
	"""Selecting a scenario shows additional information."""

	with tempfile.TemporaryDirectory() as tmpdir:
		with mock.patch.object(SavegameManager, 'scenarios_dir', new_callable=mock.PropertyMock) as m:
			m.return_value = tmpdir

			# Create a small temporary scenario
			with open(os.path.join(tmpdir, 'test_en.yaml'), 'w') as f:
				data = {
					'events': [],
					'metadata': {
						'author': 'Tester',
						'description': 'A test',
						'difficulty': 'Impossible',
						'translation_status': 'Something something status'
					}
				}
				yaml.dump(data, f)

			gui.trigger('menu/single_label')
			gui.trigger('singleplayermenu/scenario')

			# trigger update of scenario infos
			gui.find('maplist').select('test')
			gui.find('uni_langlist').select('English')

			assert gui.find('uni_map_author').text == 'Author: Tester'
			assert gui.find('uni_map_difficulty').text == 'Difficulty: Impossible'
			assert gui.find('uni_map_desc').text == 'Description: A test'
			assert gui.find('translation_status').text == 'Something something status'


@gui_test(timeout=60)
def test_free_play_hides_development_maps(gui):
	"""Maps for development and tests are not offered for free play."""
	gui.trigger('menu/single_label')
	gui.trigger('singleplayermenu/free_maps')

	maps = list(gui.find('maplist').items)
	assert 'quattro' in maps
	for name in ('development', 'mp-dev', 'test-map-tiny'):
		assert name not in maps
