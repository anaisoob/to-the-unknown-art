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

from fife import fife

import horizons.globals
from horizons.command.diplomacy import AddEnemyPair
from horizons.command.unit import Act, Attack
from horizons.component.ambientsoundcomponent import AmbientSoundComponent
from horizons.component.healthcomponent import HealthComponent
from horizons.gui.mousetools.selectiontool import SelectionTool

# development/make_attack_sound.sh
ATTACK_ORDER_SOUND = 'content/audio/sounds/attack_order.ogg'


class AttackingTool(SelectionTool):
	"""
		This will be used when attacking units are selected
		it will have to respond on right click and change cursor image when hovering enemy units
	"""

	send_hover_instances_update = False

	def __init__(self, session):
		super().__init__(session)

	def remove(self):
		# e.g. a click selected a building while the sword was shown over an enemy:
		# the next tool would keep the sword until the mouse is moved over something
		horizons.globals.fife.set_cursor_image("default")
		super().remove()

	def mousePressed(self, evt):
		if evt.getButton() == fife.MouseEvent.RIGHT and not evt.isConsumedByWidgets():
			target_mapcoord = self.session.view.cam.toMapCoordinates(
				fife.ScreenPoint(evt.getX(), evt.getY()), False)

			target = self._get_attackable_instance(evt)

			if target:
				if not self.session.world.diplomacy.are_enemies(self.session.world.player, target.owner):
					AddEnemyPair(self.session.world.player, target.owner).execute(self.session)
				attackers = [i for i in self.session.selected_instances if hasattr(i, 'attack')]
				for i in attackers:
					Attack(i, target).execute(self.session)
				if attackers:
					# the order is heard: a horn call (not on the map, not more often than
					# its min_gap in AMBIENT_SOUNDS)
					AmbientSoundComponent.play_ambient_once(ATTACK_ORDER_SOUND)
			else:
				for i in self.session.selected_instances:
					if i.movable:
						Act(i, target_mapcoord.x, target_mapcoord.y).execute(self.session)
			evt.consume()
		else:
			self.deselect_at_end = False
			super().mousePressed(evt)

	def mouseMoved(self, evt):
		super().mouseMoved(evt)
		target = self._get_attackable_instance(evt)
		if target:
			horizons.globals.fife.set_cursor_image("attacking")
		else:
			horizons.globals.fife.set_cursor_image("default")

	def _get_attackable_instance(self, evt):
		"""
		Returns target instance if mouse is over an attackable instance
		Returns None if mouse is not over an attackable instance
		"""
		instances = self.get_hover_instances(evt)

		target = None
		local_player = self.session.world.player
		for instance in instances:
			if not instance.owner:
				continue

			if instance.owner is local_player:
				continue

			# Check diplomacy state between local player and instance owner.
			if not self.session.world.diplomacy.are_enemies(local_player, instance.owner) \
				and not evt.isShiftPressed():
				continue
			takes_cannon_fire = getattr(instance, 'takes_cannon_fire', None)
			if takes_cannon_fire is not None and not takes_cannon_fire():
				continue # a building balls do not damage (a deposit, a field, the main square)
			if instance.has_component(HealthComponent):
				target = instance
		return target
