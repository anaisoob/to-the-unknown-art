# SPDX-License-Identifier: GPL-2.0-or-later
"""Optional fixed-scene D water review. Uses only the packaged game runtime.

Loaded by the separate preview launcher, never by ordinary game startup.
"""

import json
from pathlib import Path

from fife import fife

import horizons.globals
from horizons.command.unit import CreateUnit
from horizons.constants import GAME_SPEED, LAYERS, UNITS
from horizons.extscheduler import ExtScheduler
from horizons.scheduler import Scheduler
from horizons.util.loaders.sqliteanimationloader import place_image
from horizons.util.shapes import Point


def course(session):
    """A short, unobstructed course visible beside the reviewed coastline."""
    world = session.world
    candidates = []
    for x, y in sorted(world.water):
        screen = session.view.cam.toScreenCoordinates(fife.ExactModelCoordinate(x, y, 0))
        if not (200 < screen.x < 1050 and 170 < screen.y < 500):
            continue
        for dx, dy in ((1, 0), (0, 1), (1, 1), (-1, 1)):
            end = (x + dx * 7, y + dy * 7)
            finish = session.view.cam.toScreenCoordinates(fife.ExactModelCoordinate(*end, 0))
            if not (200 < finish.x < 1100 and 170 < finish.y < 500):
                continue
            if all((x + dx * step + ox, y + dy * step + oy) in world.water
                   for step in range(8) for ox in range(-2, 3) for oy in range(-2, 3)):
                score = abs((screen.x + finish.x) / 2 - 720) + abs((screen.y + finish.y) / 2 - 290)
                candidates.append((score, (x, y), end))
    assert candidates, 'no unobstructed ship course in the review frame'
    _, start, end = min(candidates)
    return start, end


class WaterReview:
    def __init__(self, session, bundle):
        self.session = session
        self.bundle = Path(bundle)
        self.data = json.loads((self.bundle / 'manifest.json').read_text())
        self.instances = []
        self.hidden = []
        self.ship = None
        self.endpoint = 1
        self.install()

    def install(self):
        session = self.session
        engine = horizons.globals.fife
        session.speed_set(GAME_SPEED.TICKS_PER_SECOND)
        session.view.set_rotation(45)
        session.view.zoom = 1
        session.view.center(*self.data['center'])
        session.ingame_gui.hide_menu()
        session.ingame_gui.message_widget.hide_text()
        # This throwaway scene is for appearance review, with one merchant ship.
        # Keep AI owners valid for normal session cleanup, but stop their activity.
        for ship in list(session.world.ships):
            ship.remove()
        for ai in (session.world.pirate, session.world.trader):
            if ai is not None:
                Scheduler().rem_all_classinst_calls(ai)
                session.world.diplomacy.add_ally_pair(session.world.player, ai)
        water = session.view.layers[LAYERS.WATER]
        by_position = {}
        for instance in water.getInstances():
            if instance.getObject().getNamespace() == 'ground_ts_deep0':
                coords = instance.getLocation().getMapCoordinates()
                by_position[('ts_deep0', round(coords.x), round(coords.y))] = instance
        for island in session.world.islands:
            for tile in island.ground_map.values():
                if tile.id in (1, 2, 5):
                    by_position[(tile._tile_set_id, tile.x, tile.y)] = tile._instance
        objects = {}
        self.animations = {}
        model = engine.engine.getModel()
        for record in self.data['records']:
            name, x, y, key = record['name'], record['x'], record['y'], record['key']
            original = by_position[name, x, y]
            original.get2dGfxVisual().setVisible(False)
            self.hidden.append(original)
            if key not in objects:
                obj = model.createObject(key, 'water_d_motion_preview')
                obj.setStatic(False)
                fife.ObjectVisual.create(obj)
                action = obj.createAction('idle')
                fife.ActionVisual.create(action)
                animation = engine.animationmanager.create('water_d_motion+' + key)
                frame_ms = self.data['duration_ms'] // self.data['frames']
                for frame in range(self.data['frames']):
                    path = self.bundle / 'frames' / key / f'{frame}@2x.png'
                    image = engine.imagemanager.load(str(path))
                    place_image(image, path)
                    image.setNearestScaling(True)
                    animation.addFrame(image, frame_ms)
                animation.setActionFrame(-1)
                action.get2dGfxVisual().addAnimation(record['rotation'], animation)
                action.setDuration(animation.getDuration())
                obj.get2dGfxVisual().addStaticImage(record['rotation'], animation.getFrame(0).getHandle())
                objects[key] = obj
                self.animations[key] = animation
            layer = water if name == 'ts_deep0' else session.view.layers[LAYERS.GROUND]
            instance = layer.createInstance(objects[key], fife.ExactModelCoordinate(x, y, 0), '')
            fife.InstanceVisual.create(instance)
            instance.setRotation(record['rotation'])
            self.instances.append((layer, instance))
        # Start together, after resources have loaded, with one shared phase.
        for _, instance in self.instances:
            instance.actRepeat('idle')
            instance.setActionRuntime(0)
        self.route = course(session)
        player = session.world.player
        self.ship = CreateUnit(player.worldid, UNITS.PLAYER_SHIP, *self.route[0])(player)
        self.ship.move(Point(*self.route[1]))
        ExtScheduler().add_new_object(self.patrol, self, run_in=.5, loops=-1)

    def patrol(self):
        if not self.session.is_alive or self.ship is None:
            ExtScheduler().rem_all_classinst_calls(self)
            return
        # The review material is deliberately limited to the demonstrated camera.
        # Lock rotation so turning the camera cannot silently show wrong shore art.
        if self.session.view.cam.getRotation() != 45:
            self.session.view.set_rotation(45)
        if not self.ship.is_moving():
            self.endpoint = 1 - self.endpoint
            self.ship.move(Point(*self.route[self.endpoint]))


def install(session, bundle):
    if getattr(session, '_water_d_review', None) is not None:
        return session._water_d_review
    review = WaterReview(session, bundle)
    session._water_d_review = review
    return review
