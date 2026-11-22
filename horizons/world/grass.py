# SPDX-License-Identifier: GPL-2.0-or-later

"""Shared, coordinate-stable HD habitat tiles and tree litter decoration."""

PERIOD = 12
LAND_PREFIX = 'ts_habitat'
COAST_PREFIX = 'ts_habitatcoast'


def habitat_set(x, y, coast=False, rotation=45):
	index = (x % PERIOD) * PERIOD + y % PERIOD
	return f'{COAST_PREFIX}{index}_r{rotation}' if coast else f'{LAND_PREFIX}{index}'


def add_tree_litter(tree):
	"""A shared soft patch below a tree; no simulation state or random numbers."""
	x, y = tree.position.origin.to_tuple()
	# Do not let the decorative patch spill over beaches or open water.
	if any((tile := tree.island.ground_map.get((x + dx, y + dy))) is None or tile.id != 3
	       for dx in range(-3, 4) for dy in range(-3, 4)):
		return None
	from fife import fife

	import horizons.globals
	from horizons.constants import LAYERS
	from horizons.util.loaders.actionsetloader import ActionSetLoader
	from horizons.util.loaders.sqliteanimationloader import place_image

	model = horizons.globals.fife.engine.getModel()
	try:
		obj = model.createObject('forest_litter', 'habitat')
		obj.setBlocking(False)
		fife.ObjectVisual.create(obj)
		loader = horizons.globals.fife.animationloader.load_image
		for rotation, frames in ActionSetLoader.get_set('as_forest_litter0')['idle'].items():
			path = next(iter(frames))
			img = loader(path, 'as_forest_litter0', 'idle', rotation)
			place_image(img, path)
			obj.get2dGfxVisual().addStaticImage(rotation, img.getHandle())
	except fife.NameClash:
		obj = model.getObject('forest_litter', 'habitat')
	layer = tree.session.view.layers[LAYERS.FIELDS]
	instance = layer.createInstance(obj, fife.ExactModelCoordinate(x, y, 0), '')
	fife.InstanceVisual.create(instance)
	return instance


def remove_tree_litter(tree):
	patch = getattr(tree, '_litter', None)
	if patch is not None:
		from horizons.constants import LAYERS
		tree.session.view.layers[LAYERS.FIELDS].deleteInstance(patch)
		tree._litter = None
