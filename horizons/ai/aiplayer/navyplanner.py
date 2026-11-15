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

import logging
import math

from horizons.ai.aiplayer.goal.combatship import FRIGATE_CANNONS
from horizons.component.healthcomponent import HealthComponent
from horizons.constants import BUILDINGS, GAME_SPEED
from horizons.scheduler import Scheduler
from horizons.util.python.callback import Callback
from horizons.world.units.fightingship import FightingShip
from horizons.world.units.pirateship import PirateShip


class NavyPlanner:
	"""Decides how many warships an AI player wants.

	The AI does not copy the fleet of its strongest rival. It wants
	* a small home guard: a frigate per settlement (not feeder islands), up to HOME_GUARD;
	* a share (personality: threat_ratio) of the warships it has *seen* near its
	  settlements and ships, counted fully for players at war with it (the pirate),
	  a little (peace_weight) for the others. Each warship counts until it was not seen
	  for forget_minutes, or sank;
	* when attacked (one of its ships took damage or sank near a hostile warship),
	  alarm_ships more for alarm_minutes, and alarm_ships_after_loss more if it lost a
	  warship.
	  While alarmed, its combat ship and cannon goals get their alarm priority;
	* never more than one warship per residences_per_ship residences (at least one),
	  and never more than max_ships.
	The state is not saved: after loading, the AI looks around again (its memory of
	sightings and attacks starts empty).

	It also keeps a map of danger (danger_near), for where to put towers: cells of
	DANGER_CELL tiles where it saw hostile warships near its settlements (danger_seen
	each time) or where its buildings and ships were hit (danger_hit), fading out over
	danger_minutes.
	"""

	log = logging.getLogger("ai.aiplayer.navy")

	TICK_SECONDS = 30
	HOME_GUARD = 2
	SIGHT = 30 # tiles around its warehouses and ships in which the AI sees warships
	ATTACK_SIGHT = 20 # tiles: a hostile warship this close when a ship took damage
	DANGER_CELL = 5 # tiles: the danger map is kept in cells of this size

	def __init__(self, owner):
		self.owner = owner
		self.session = owner.session
		self.personality = owner.personality_manager.get('NavyPlanner')
		self._sightings = {} # {player: {warship: tick last seen}}
		self._alarm_until = -1 # tick
		self._alarm_ships = 0
		self._health = {} # {ship: health at the last tick}
		self._sunk_under_fire = False # a ship of it was removed near a hostile warship
		self._warships = set() # its warships at the last tick
		self.wanted = 0
		self._danger = {} # {(cell x, cell y): (weight, tick of the last note)}
		Scheduler().add_new_object(Callback(self.tick), self, run_in=1)

	def end(self):
		Scheduler().rem_all_classinst_calls(self)

	@property
	def alarmed(self):
		return Scheduler().cur_tick < self._alarm_until

	def at_war(self):
		"""At war with another player (the pirate, at war with everybody, does not count
		by himself), or attacked a little while ago (alarmed, by the pirate too)."""
		if self.alarmed:
			return True
		world = self.session.world
		for player in world.players:
			if player is self.owner or player is world.pirate or player is world.trader:
				continue
			if world.diplomacy.are_enemies(self.owner, player):
				return True
		return False

	def note_danger(self, position, weight):
		"""Remember danger at *position* (a Point): a hostile warship there, or a hit."""
		cell = (position.x // self.DANGER_CELL, position.y // self.DANGER_CELL)
		now = Scheduler().cur_tick
		# a long bombardment of one place must not outweigh everything else
		weight = min(self.personality.danger_cell_cap, self._danger_weight(cell, now) + weight)
		self._danger[cell] = (weight, now)

	def _danger_weight(self, cell, now):
		"""The weight of *cell* now: it fades out over danger_minutes after the last note."""
		if cell not in self._danger:
			return 0.0
		weight, tick = self._danger[cell]
		fade = self.personality.danger_minutes * 60 * GAME_SPEED.TICKS_PER_SECOND
		return weight * max(0.0, 1.0 - (now - tick) / fade)

	def danger_near(self, point, radius, guarded=None):
		"""The danger noted within *radius* tiles of *point* (cell centres), not counting
		cells for which *guarded(x, y)* is true (already covered by guns)."""
		now = Scheduler().cur_tick
		size = self.DANGER_CELL
		total = 0.0
		for cell in self._danger:
			cx, cy = cell[0] * size + size / 2, cell[1] * size + size / 2
			if (cx - point.x) ** 2 + (cy - point.y) ** 2 <= radius * radius \
			   and (guarded is None or not guarded(cx, cy)):
				total += self._danger_weight(cell, now)
		return total

	def _forget_danger(self, now):
		for cell in [cell for cell in self._danger if self._danger_weight(cell, now) <= 0]:
			del self._danger[cell]

	def warships(self):
		return [ship for ship in self.owner.ships
		        if isinstance(ship, FightingShip) and not isinstance(ship, PirateShip)]

	def tick(self):
		Scheduler().add_new_object(Callback(self.tick), self,
		                           run_in=self.TICK_SECONDS * GAME_SPEED.TICKS_PER_SECOND)
		if self.owner._enabled:
			self.update()

	def update(self):
		now = Scheduler().cur_tick
		self._look_around(now)
		self._notice_attacks(now)
		self.wanted = self._wanted(now)
		have = len(self.warships()) + self.owner.unit_builder.num_combat_ships_being_built
		self.owner.need_more_combat_ships = have < self.wanted
		self.log.debug('%s wants %d warships, has %d (alarmed: %s)', self.owner, self.wanted, have, self.alarmed)

	def _is_hostile(self, player):
		# the pirate too, as he is at war with everybody
		return self.session.world.diplomacy.are_enemies(self.owner, player)

	def _weight(self, player):
		if self._is_hostile(player):
			return 1.0
		if self.session.world.diplomacy.are_allies(self.owner, player):
			return 0.0
		return self.personality.peace_weight

	def _lookout_points(self):
		points = [ship.position for ship in self.owner.ships]
		for settlement_manager in self.owner.settlement_managers:
			for warehouse in settlement_manager.settlement.buildings_by_id.get(BUILDINGS.WAREHOUSE, []):
				points.append(warehouse.position.center)
		return points

	def _settlement_points(self):
		return [warehouse.position.center
		        for settlement_manager in self.owner.settlement_managers
		        for warehouse in settlement_manager.settlement.buildings_by_id.get(BUILDINGS.WAREHOUSE, [])]

	def _look_around(self, now):
		points = self._lookout_points()
		seen = {} # {player: {ship, ...}}
		for ship in self.session.world.ships:
			if ship.owner is self.owner or ship.owner is None or not isinstance(ship, FightingShip):
				continue
			if any(point.distance(ship.position) <= self.SIGHT for point in points):
				seen.setdefault(ship.owner, set()).add(ship)
		for player, ships in seen.items():
			sightings = self._sightings.setdefault(player, {})
			for ship in ships:
				sightings[ship] = now
			if self._is_hostile(player):
				for ship in sorted(ships, key=lambda ship: ship.worldid):
					if any(point.distance(ship.position) <= self.SIGHT for point in self._settlement_points()):
						self.note_danger(ship.position, self.personality.danger_seen)
		self._forget_danger(now)
		# a warship counts until it was not seen for a while, or sank
		forget = self.personality.forget_minutes * 60 * GAME_SPEED.TICKS_PER_SECOND
		alive = set(self.session.world.ships)
		for player, sightings in list(self._sightings.items()):
			for ship, seen_at in list(sightings.items()):
				if now - seen_at > forget or ship not in alive:
					del sightings[ship]
			if not sightings:
				del self._sightings[player]

	def _hostile_warship_near(self, position):
		for ship in self.session.world.get_ships(position, self.ATTACK_SIGHT):
			if isinstance(ship, FightingShip) and ship.owner is not None and self._is_hostile(ship.owner):
				return True
		return False

	def _notice_attacks(self, now):
		damaged = False
		health = {}
		for ship in self.owner.ships:
			if not ship.has_component(HealthComponent):
				continue
			health[ship] = ship.get_component(HealthComponent).health
			if health[ship] < self._health.get(ship, health[ship]) and self._hostile_warship_near(ship.position):
				damaged = True
				self.note_danger(ship.position, self.personality.danger_hit)
		self._health = health
		if self._sunk_under_fire:
			damaged = True
			self._sunk_under_fire = False
		warships = set(self.warships())
		lost = bool(self._warships - warships)
		self._warships = warships

		alarm_ships = 0
		if lost:
			alarm_ships = self.personality.alarm_ships_after_loss
		elif damaged:
			alarm_ships = self.personality.alarm_ships
		if alarm_ships:
			if not self.alarmed:
				self._alarm_ships = 0
			self._alarm_ships = max(self._alarm_ships, alarm_ships)
			self._alarm_until = now + self.personality.alarm_minutes * 60 * GAME_SPEED.TICKS_PER_SECOND
			self.log.info('%s is attacked: alarm for %d more warships', self.owner, self._alarm_ships)

	def ship_removed(self, ship):
		"""AIPlayer.remove_unit: a ship sunk since the last tick did not lose health the
		planner could see, so it looks where it went down, when it went down."""
		if ship.has_component(HealthComponent) and self._hostile_warship_near(ship.position):
			self._sunk_under_fire = True

	def cannons_wanted(self):
		"""Cannons to keep in stock: those of the warships still wanted, or of one."""
		missing = self.wanted - len(self.warships()) - self.owner.unit_builder.num_combat_ships_being_built
		return FRIGATE_CANNONS * max(1, missing)

	def threat(self):
		return sum(self._weight(player) * len(ships) for player, ships in self._sightings.items())

	def _wanted(self, now):
		settlements = sum(1 for manager in self.owner.settlement_managers if not manager.feeder_island)
		wanted = min(self.HOME_GUARD, settlements)
		wanted += math.ceil(self.personality.threat_ratio * self.threat() - 1e-9)
		if self.alarmed:
			wanted += self._alarm_ships
		residences = sum(len(manager.settlement.buildings_by_id.get(BUILDINGS.RESIDENTIAL, []))
		                 for manager in self.owner.settlement_managers)
		cap = min(self.personality.max_ships, max(1, residences // self.personality.residences_per_ship))
		return min(wanted, cap)
