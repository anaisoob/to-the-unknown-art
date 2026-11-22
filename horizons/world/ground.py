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
import os

from fife import fife

import horizons.globals
from horizons.constants import GROUND, LAYERS
from horizons.util.loaders.sqliteanimationloader import place_image
from horizons.util.loaders.tilesetloader import TileSetLoader
from horizons.util.loaders.water import start_animation, synchronised
from horizons.world.grass import habitat_set


def _phase_animation(animation, name, offset):
	"""Share image frames in a different order, so phase survives action restarts."""
	shifted = horizons.globals.fife.animationmanager.create(name)
	count = int(animation.getFrameCount())
	for frame in range(count):
		index = (frame + offset) % count
		shifted.addFrame(animation.getFrame(index), animation.getFrameDuration(index))
	shifted.setActionFrame(-1)
	return shifted


class SurfaceTile:
	is_water = False
	layer = LAYERS.GROUND

	__slots__ = ('x', 'y', 'settlement', 'blocked', 'object', 'session', '_instance', '_tile_set_id', '_rotation')

	def __init__(self, session, x, y):
		"""
		@param session: Session instance
		@param x: int x position the ground is created.
		@param y: int y position the ground is created.
		"""
		self.x = x
		self.y = y

		self.settlement = None
		self.blocked = False
		self.object = None
		self.session = session
		self._rotation = 45
		self._tile_set_id = habitat_set(x, y, coast=self.id == 4) if self.id in (3, 4) else horizons.globals.db.get_random_tile_set(self.id)

		layer = session.view.layers[self.layer]
		# actualy this should be x + 0.5, y + 0.5, since that's the center of the tile area
		# however, other code depends on the current alignment.
		# it this is changed, it should also be changed for buildings and units
		self._instance = layer.createInstance(self._fife_objects[self._tile_set_id],
		                                      fife.ExactModelCoordinate(x, y, 0),
		                                      "")
		fife.InstanceVisual.create(self._instance)
		actions = self._animation_actions.get(self._tile_set_id, ())
		if actions and os.environ.get('UH_COAST_ANIMATION', '1') != '0':
			# Cosmetic and deterministic: do not consume the simulation's random stream.
			phase = ((x * 73856093) ^ (y * 19349663)) % len(actions)
			if synchronised(self._tile_set_id):
				start_animation(self._instance, actions[phase])
			else:
				self._instance.actRepeat(actions[phase])

	def __str__(self):
		return (f"SurfaceTile(id={self.id}, shape={self.shape}, x={self.x}, y={self.y}, water={self.is_water}, obj={self.object})"
		       )

	def act(self, rotation):
		self._rotation = rotation
		if self.id in (3, 4):
			# Texture views follow the camera directly; preserve map coastline orientation
			# separately so coordinate-based materials join in every camera rotation.
			if self.id == 4:
				wanted = habitat_set(self.x, self.y, coast=True, rotation=rotation)
				if wanted != self._tile_set_id:
					layer = self.session.view.layers[self.layer]
					layer.deleteInstance(self._instance)
					self._tile_set_id = wanted
					self._instance = layer.createInstance(self._fife_objects[wanted],
					    fife.ExactModelCoordinate(self.x, self.y, 0), '')
					fife.InstanceVisual.create(self._instance)
			self._instance.setRotation(0)
		else:
			self._instance.setRotation(rotation)

	@property
	def rotation(self):
		if self.id in (3, 4):
			return self._rotation
		# workaround for FIFE's inconsistent rotation rounding
		return int(round(self._instance.getRotation() / 45.0)) * 45


class Ground(SurfaceTile):
	"""Default land surface"""
	pass


class Water(SurfaceTile):
	"""Default water surface"""
	is_water = True
	layer = LAYERS.WATER


class WaterDummy(Water):
	def __init__(self, session, x, y):
		# no super call, we don't have an instance
		self.x = x
		self.y = y

		self.settlement = None
		self.blocked = False
		self.object = None


class GroundClass(type):
	"""
	@param id: ground id.
	"""
	log = logging.getLogger('world')

	def __init__(self, db, id, shape):
		"""
		@param id: id in db for this specific ground class
		@param db: DbReader instance to get data from
		"""
		self.id = id
		self.shape = shape
		self._fife_objects = None
		self.velocity = {}
		self.classes = ['ground[' + str(id) + ']']
		for (name,) in db("SELECT class FROM ground_class WHERE ground = ?", id):
			self.classes.append(name)
		if id != -1:
			self._loadObject(db)

	def __new__(self, db, id, shape):
		"""
		@param id: ground id.
		@param shape: ground shape (straight, curve_in, curve_out).
		"""
		if id == GROUND.WATER[0]:
			return type.__new__(self, f'Ground[{id:d}-{shape}]', (Water,), {})
		elif id == -1:
			return type.__new__(self, f'Ground[{id:d}-{shape}]', (WaterDummy,), {})
		else:
			return type.__new__(self, f'Ground[{id:d}-{shape}]', (Ground,), {})

	def _loadObject(cls, db):
		"""Loads the ground object from the db (animations, etc)"""
		cls._fife_objects = {}
		cls._animation_actions = {}
		tile_sets = TileSetLoader.get_sets()
		model = horizons.globals.fife.engine.getModel()
		load_image = horizons.globals.fife.animationloader.load_image
		tile_set_data = db("SELECT set_id FROM tile_set WHERE ground_id=?", cls.id)
		for tile_set_row in tile_set_data:
			tile_set_id = str(tile_set_row[0])
			cls_name = f'{cls.id:d}-{cls.shape}'
			cls.log.debug('Loading ground %s', cls_name)
			fife_object = None
			try:
				fife_object = model.createObject(cls_name, 'ground_' + tile_set_id)
			except fife.NameClash:
				cls.log.debug('Already loaded ground %d-%s', cls.id, cls.shape)
				fife_object = model.getObject(cls_name, 'ground_' + tile_set_id)
				return

			fife.ObjectVisual.create(fife_object)
			visual = fife_object.get2dGfxVisual()
			rotations = tile_sets[tile_set_id][cls.shape]
			animated = any(len(frames) > 1 for frames in rotations.values())
			if animated:
				fife_object.setStatic(False)
				phases = 1 if synchronised(tile_set_id) else 4
				actions = [fife_object.createAction(f'idle_{phase}') for phase in range(phases)]
				for action in actions:
					fife.ActionVisual.create(action)
				cls._animation_actions[tile_set_id] = tuple(f'idle_{phase}' for phase in range(phases))
			for rotation, data in rotations.items():
				if not data:
					raise KeyError(f'No data found for tile set `{tile_set_id}` in rotation `{rotation}`. '
						f'Most likely the shape `{cls.shape}` is missing.'
						)
				for index, filename in enumerate(data):
					img = load_image(filename, tile_set_id, cls.shape, str(rotation))
					# Align every frame with the tile center and preserve the ground's
					# nearest filtering, including when frames share an atlas texture.
					place_image(img, filename)
					if hasattr(img, 'setNearestScaling') and not os.environ.get('UH_GROUND_SMOOTH'):
						img.setNearestScaling(True)
					if hasattr(img, 'setTileOverlap'):
						img.setTileOverlap(tile_set_id not in (
							'ts_shallow0', 'ts_shallow-deep0', 'ts_beach-shallow-waves0'))
					if index == 0:
						visual.addStaticImage(rotation, img.getHandle())
				if animated:
					anim = horizons.globals.fife.animationloader.loadResource(
						f'{tile_set_id}+{cls.shape}+{rotation}')
					for phase, action in enumerate(actions):
						phased = anim if phase == 0 else _phase_animation(
							anim, f'{tile_set_id}+{cls.shape}+{rotation}+phase_{phase}',
							phase * int(anim.getFrameCount()) // len(actions))
						action.get2dGfxVisual().addAnimation(int(rotation), phased)
						action.setDuration(phased.getDuration())

			# Save the object
			cls._fife_objects[tile_set_id] = fife_object


class MapPreviewTile:
	"""This class provides the minimal tile implementation for map preview."""

	def __init__(self, x, y, id):
		super().__init__() # TODO: check if this call is needed
		self.x = x
		self.y = y
		self.id = id
		self.classes = ()
		self.settlement = None
