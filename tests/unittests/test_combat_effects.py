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

"""The animations of combateffects are removed while they still show nothing.

An effect is removed when it has been shown for its duration. As an animation played
once comes to its end, the engine may show its first frame again for a moment (a
sunk ship came back for a moment). So every animation goes on with empty frames
for a while after its duration, and the effect is gone before that runs out.
"""

import glob
import os

import pytest
from PIL import Image

from horizons.util.loaders.loader import GeneralLoader
from horizons.world import combateffects

TAIL = 0.5 # seconds of empty frames at least (an update every 0.05 s, at up to 10x speed)

ANIMATIONS = [(f'content/gfx/units/effects/as_combatfx0/{action}', duration)
              for action, duration in combateffects.DURATIONS.items()]
ANIMATIONS += [(folder, combateffects.SINK_DURATION)
               for folder in sorted(glob.glob('content/gfx/units/ships/*/as_*/sink'))]


def test_every_ship_can_sink():
	ships = sorted(glob.glob('content/gfx/units/ships/*/as_*'))
	assert ships
	assert [os.path.dirname(folder) for folder, _ in ANIMATIONS if '/ships/' in folder] == ships


@pytest.mark.parametrize('folder,duration', ANIMATIONS)
def test_empty_frames_follow_the_effect(folder, duration):
	rotations = GeneralLoader._load_rotation(folder)
	assert set(rotations) == set(range(0, 360, 45))
	for frames in rotations.values():
		ends = sorted(frames.items(), key=lambda item: item[1])
		total = ends[-1][1]
		assert total >= duration + TAIL - 1e-6
		step = total / len(ends)
		for path, end in ends:
			if end - step >= duration - 1e-6: # starts once the effect is over
				with Image.open(path) as image:
					assert image.getchannel('A').getbbox() is None, path
