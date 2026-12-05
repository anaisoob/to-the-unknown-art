#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Standalone optional D review launcher, copied into a standard Linux build."""

import importlib.util
import json
import os
import sys
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1]
BUNDLE = Path(__file__).resolve().parent
os.chdir(PACKAGE)
sys.path.insert(0, str(PACKAGE))

from horizons.constants import GFX, PATHS

GFX.USE_ATLASES = True
PATHS.DB_FILES += (PATHS.ATLAS_DB_PATH,)

import horizons.main as game_main
from horizons.extscheduler import ExtScheduler

start_game = game_main.start_singleplayer


def load_review(*args, **kwargs):
    session = start_game(*args, **kwargs)
    ExtScheduler().add_new_object(lambda: start_review(session), session, run_in=.1)
    return session


def start_review(session):
    spec = importlib.util.spec_from_file_location('water_d_runtime', BUNDLE / 'runtime.py')
    runtime = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runtime)
    review = runtime.install(session, BUNDLE)
    smoke_dir = os.environ.get('TTU_WATER_D_SMOKE_DIR')
    if smoke_dir:
        ExtScheduler().add_new_object(lambda: check_entrypoint(review, Path(smoke_dir)), review, run_in=2)


def check_entrypoint(review, destination):
    import horizons.globals
    import horizons.main

    destination.mkdir(parents=True, exist_ok=True)
    engine = horizons.globals.fife
    assert type(engine.animationloader).__name__ == 'SQLiteAtlasLoader'
    assert review.ship.is_moving()
    assert review.instances[0][1].getActionRuntime() > 0
    engine.engine.getRenderBackend().captureScreen(str(destination / 'launcher.png'))
    checks = {'standalone_entrypoint': True, 'packaged_atlas': True,
              'instances': len(review.instances), 'ship_moves': True,
              'sea_animation_runtime_ms': review.instances[0][1].getActionRuntime()}
    (destination / 'launcher-checks.json').write_text(json.dumps(checks, indent=2) + '\n')
    ExtScheduler().add_new_object(horizons.main.quit, review, run_in=.2)


game_main.start_singleplayer = load_review
if len(sys.argv) == 1:
    sys.argv += ['--sp-seed', '42', '--load-game', str(BUNDLE / 'scene.sqlite')]
sys.argv.append('--no-atlas-generation')

import run_ttu

run_ttu.main()
