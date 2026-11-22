# Roadmap (To The Unknown)

To The Unknown, a fork of Unknown Horizons on FIFE 0.5 (fifengine `main`, SDL3),
developed on the `local/main` branches of this repository and of
`external/fifengine`, published as https://github.com/anaisoob/to-the-unknown
and https://github.com/anaisoob/fifengine. Nothing is sent to Unknown Horizons;
upstream changes are merged in when useful.

How to build and run: `development/build_fife.sh` (FIFE under `external/`),
`source development/fife_env.sh`, `development/package_linux.sh` (self-contained
Linux tarball in `dist/`).

## Done

- Build: FIFE `main` built locally with vcpkg (`development/build_fife.sh`), CMake 4.3
  fetched automatically, `uv run` works from source on Python 3.13 (and 3.14).
- Packaging: self-contained Linux x86_64 tarball with its own Python 3.13 and FIFE,
  runs on Arch without building there.
- FIFE: HiDPI (Wayland display scaling) for the SDL renderer, the frame fills the
  window; the system cursor is hidden again (no second cursor).
- UI: pause menu labels aligned with their icons; loading screen centered in the
  actual window size; build-related tab no longer jumps into tree building when
  opened with the mouse (auto-select only with the `b` hotkey).
- Tearing: the "destroy buildings outside the range" question is asked by the
  tearing tool before the command (no dialogs for AI tears, no multiplayer desync,
  cancel tears nothing).
- Autosave: verified and tested; a failing autosave no longer opens the "save as"
  dialog or crashes on an unwritable directory, it reports once per game.
- Tests: all unit/game tests and GUI tests pass; former xfails (barracks, trade
  route) fixed; order-dependent game test failures fixed.
- Own name and home: "To The Unknown" in the window, menu, logo (`development/make_logo.py`)
  and all translations; own user directories (`to-the-unknown`), those of Unknown
  Horizons are copied on the first start; versions from tags `vX.Y.Z`; release
  builds look for new GitHub releases; no Unknown Horizons master server
  (multiplayer default `localhost:2002`); bug reports go to the fork's issues.
- Graphics: no dark grid lines between ground tiles when zoomed, and no thin
  flickering lines on HiDPI displays (FIFE patches: ground tiles scaled without
  filtering, drawn a pixel larger so neighbours overlap); animations with ten or more frames play
  in order (pigsty, signal fire, ...).
- Atlases: sprites are packed with a one pixel border of their own edge pixels on a
  transparent background; filtering no longer pulls in the magenta background or
  neighbouring sprites (purple lines along fish and the pirate ship when zoomed or
  on HiDPI displays).
- Tooltips: a reused tooltip (status icons on the map) gets the size of its text.
- HiDPI text: FIFE's extra font scaling (display scale / pixel density, e.g. 1.25 on
  a 125 % display without HiDPI window pixels) is off, text no longer outgrows the
  fixed-size widgets (cut tab headlines, hint text over the line). The minimap and the
  tab panel keep a margin from the window edge; the city name is placed by its real
  width and no longer slides under the minimap.
- Packaging: `to-the-unknown-<version>-linux-x86_64.tar.gz` plus
  `...-engine-source.tar.gz` (sources of the LGPL parts), only runtime packages.

## Next

1. **Nicer main menu** (first priority)
   - Done: column of entries on a dark panel at the left, background covering the
     whole window, hover highlight, follows window resizes; "Continue" (newest
     save); dialogs and popups as flat cards with a dark frame, dimmed background.
   - Next: dialog contents (parchment-styled widgets, the unifont text in the
     scenario details), settings tab ribbons.

2. **Find and fix crashes**
   - AI soak games (random maps, AI players, fast-forwarded) and the long tutorial
     tests; fix every crash or hang they find.
   - Collect logs from real games (`~/.local/share/to-the-unknown/log/`).
   - Known bug: the doctor does not heal the black death. Its herb carrier
     (BuildingCollector) also picks `RES.BLACKDEATH` up from infected houses (settlers
     provide it via `additional_provided_resources`) without calling `recover()`, so
     the house stays infected, the DisasterRecoveryCollector finds nothing to collect
     and the residents keep dying. Fix: only DisasterRecoveryCollector may take
     `RES.FIRE` / `RES.BLACKDEATH` (fixed this way in the Godot port).
   - Known bug: a ship that does not fight flees from its own side's balls. Every ball
     falling within `NEAR_MISS` (weapon.py) calls `Ship.under_fire`, so the warehouse
     battery firing at a pirate makes the player's own ship beside it flee. And an idle
     ship has no move to resume, so after the flight it stays where it fled to. Fix (done
     this way in the Godot port): only balls of an enemy of the ship's owner scare it;
     after the flight an idle ship sails back to where it was, a damaged one to the
     nearest own warehouse for repairs.

3. **Military and combat**
   - Barracks: more than the swordsman (the scout production line is an empty
     placeholder).
   - Ground combat and its use by the AI.
   - Done: a damaged ship sails slower (down to half speed with no health left) and is
     repaired at a warehouse of its owner (2 % every 2 s, not within 10 s of a hit);
     a chasing ship sets a new course when its target sails off; only the ship hit
     takes the whole cannon damage, the ones near it 30 %; pirate ships mend at sea
     (1 % every 2 s) while they do not fight; cannon damage 2 instead of 7 (a huker
     sank in ~9 s under one frigate, now ~32 s); a horn call when an attack is
     ordered (CC0 "War Horns" by Eldritch Grim); powder smoke at the side of a ship
     without fire animation (the pirate), a flash with splinters where a ball hits,
     a column of water where it falls into the sea that leaves ripples (1.2 s), with
     hit and splash sounds (horizons/world/combateffects.py,
     development/make_combat_fx.py); a destroyed ship heels over and goes under in
     4 s behind a soft, rippling waterline with broken foam, rings linger on the
     water after the masts are gone, with splashes and the sound of breaking wood
     ('sink' action of every ship, development/make_sink_frames.py, 48 frames); the
     wreck uses the ship class's FIFE object (the ship's own one dies with it);
     fishing boats stay off the minimap, as before; fishing
     boats do not sail through other ships either (no gap kept) and cross the beach
     edge only where they must; a ship that finds its way taken three times in a row
     (and no way around, e.g. in a bay one tile wide) passes through.
   - Sea combat (asked for 2026-11-14):
     - smarter defence: a ship under fire fires back if it is a warship, other
       ships flee (done for trading ships on feature/naval-war, also saved);
     - done on feature/naval-war: balls scatter with distance (`SPREAD` in
       horizons/world/units/weapon.py, session random);
     - the small fishing boats can be targeted too, and flee home to their
       fisherman when attacked;
     - smoke over a badly damaged ship while it is being fought, not later when it
       only lies there with little health in peace time;
     - ships can attack buildings (on the coast, in cannon range), which lose health
       much slower than ships;
     - a damaged ship hits less hard: the more damaged, the less damage its cannons do.
   - Sea combat, proposed 2026-11-14 (not asked for yet):
     - the pirate ship has no fire animation (only idle and move; its powder smoke
       comes from horizons/world/combateffects.py): render fire_left/fire_right with
       cannons run out, maybe cannons on its deck at all;
     - Done (merged 2026-11-15): a message when an own ship is attacked
       (once a minute per ship; a click looks at where it was hit) and an alarm bell
       (development/make_alarm_sound.py, at most every 20 s) for attacked ships and
       shelled buildings; the horn stays the sound of an own attack order. Fixed on
       the way: a new unit never heard of its damage (Unit registered _on_damage
       before it had components), so its health bar did not pop up when hit;
     - Proposed 2026-11-15 (not built): a message with the ship's bell when an own
       ship needs repair (e.g. below 50 % health, once per ship until it is mended),
       and a way to send it to the nearest own warehouse to be repaired: a button in
       the message or in the ship's menu, or (to discuss) by itself when it has no
       order and nobody is fighting it. A ship on a trade route would take up its
       route again once mended. Ships are repaired at their own warehouses already
       (Ship.start_repairs); the nearest one could reuse the flight's search
       (`world.get_warehouses`), mind long ship paths (see Performance);
     - Repairs cost materials (to discuss, 2026-11-15): now ships mend at their own
       warehouses and damaged buildings mend themselves, all for free. Instead each
       repair step would take a little from the settlement's stock: boards for ships
       and buildings, tools as well for warships (later bricks for brick buildings),
       e.g. in proportion to the health given back. Without them the repair waits
       (the ship or building shows why, like a production missing its inputs). The
       AI would keep some boards and tools for it (ResourceManager requirements) and
       buy them at war; the pirate's ships go on mending at sea for free. Mind that
       the warehouse must not stay silent for good when a settlement runs out;
     - a sunk ship loses its cargo (floating goods to pick up?); sinking a pirate
       brings a reward in gold;
     - a warship can escort a trade ship (follow it, defend it); AI warships guard
       their trade routes;
     - tooltips that explain the stances of a warship;
     - pirates: now there is always exactly one pirate ship, and a sunk one is
       replaced within 2 s somewhere at random (`Pirate.ship_count`,
       `maintain_ship_count`). Instead: a new pirate ship now and then (a few
       minutes after the last one sank), and a few of them at the same time on
       bigger maps or later in the game, but never too many (e.g. at most 3).
   - Done (feature/warehouse-defence, merged 2026-11-15): the warehouse fires at warships
     at war with its owner (the pirate too) within 12 tiles of its middle, two built-in
     cannons that need no cannons in stock (`Battery`, horizons/world/building/battery.py);
     ships can damage it but not destroy it (`health_floor`), below 30 % health it falls
     silent until mended. Before, cannon balls did not damage buildings at all
     (`get_health_instances` has only units); now a ball damages the buildings of the
     shooter's enemies within its attack radius (`Weapon._buildings_hit`, not roads,
     fields and nature; who fired is saved with the balls in flight, savegame rev 80).
     Damaged buildings mend 1 % every 2 s after 15 s without a hit; a building shot down
     leaves rubble on each of its tiles for 5 minutes (`Rubble`, graphics from
     development/make_rubble.py; a mine gives its deposit back instead). Not shootable:
     fields, trees, deposits, fish (`BasicBuilding.shootable`). A health bar over a
     building of the local player after a hit (10 s), over the target of his ships while
     they attack it, and while a damaged one is selected (`health_bar_shown`). Messages: under fire
     (once a minute per settlement), shot down, warehouse silent. Warships attack
     buildings only when ordered (an automatic answer to a warehouse's fire was tried and
     dropped: the user's ship sailed off to shell a port).
     Wooden tower: 3000 health, fires at warships and soldiers only (`Tower._stance_tick`).
     AI: `CoastalTowerGoal` builds 2 towers per settlement on the coast while at war
     (`NavyPlanner.at_war`: war with a non-pirate player, or alarmed), only with the
     cannons in stock; the materials it lacks for one go to the top of its buy list
     (`CoastalTowerGoal.missing_materials`, else a settlement without tools and cannons
     never got a tower); `TowerEvaluator`: own buildings in reach (15) not guarded yet first,
     then danger (`NavyPlanner.danger_near`: hostile warships seen near settlements, hits
     on its buildings and ships, fading over 20 min, at most 10 per cell, a building hit
     counted once per 30 s, only where not guarded yet; not saved), sea only to tell similar
     places apart. Buildings in a tower's reach: 4.8 on average before, 12.9 after.
     tests/game/long/test_ai_towers.py.
     Destruction in real time: `CombatEffects.collapse` (a building shot down) and the
     sinking run at the normal speed whatever the game speed (instance time multiplier
     undoes the map's; age counted in real time; nothing while paused). A setting to
     slow the game down on losses was proposed (by GPT) and not wanted.
     `BasicBuilding.takes_cannon_fire` decides what balls damage and what the attack
     cursor accepts (not nature, roads, ruins, the main square). Shore guns
     (`battery.shore_guns`): stances do not pick targets under them, a place held under
     them moves to the edge (`_keep_out_of_shore_guns`), and a ship shelled while idle,
     attacking or sailing back by its stance gives up and pulls back
     (`FightingShip.shelled_from`, not with NoneStance); orders go on.
     Open: a stone coastal fort for the citizens (new graphics; like the warehouse it
     would only fall silent); the AI does not shell settlements;
     repairs of buildings and ships are free (see "Repairs cost materials" above).
   - Pirate ambushes, agreed 2026-11-15 (not built yet). Now he hunts lone trading
     ships (PirateCombatManager) but roams to random points away from settlements,
     so he finds them by chance. Plan:
     - he remembers where he saw trading ships (a place counts more the more often
       he saw ships there, old sightings fade) and goes back there to lie in wait;
       he knows only what he saw, the player can feel it and change the route or
       send an escort;
     - now and then a tip ("heard in a tavern"): one leg of a real trade route, he
       waits on its part more than 15 tiles from any warehouse, so short routes
       along a coast stay safe;
     - each time he puts to sea about 50 % random roaming, 35 % an ambush at a
       remembered place, 15 % a tip; he waits about 2 minutes, then sails on;
     - no tips in the first ~20 minutes, never the same route twice in a row; the
       safe zone, guard and one minute chase stay;
     - the memory is saved (a savegame upgrade);
     - later maybe: a message "rumour has it the pirate lurks between X and Y".

4. **Quality of life**
   - Idea (2026-11-16, later): quick build menu on right click. A right click on land
     of an own settlement while nothing is selected (today it does nothing there) opens a
     small row of icons at the cursor: the last 4-6 buildings built (kept in the player's
     settings, not in the savegame), road, tear, the full build menu. An icon starts the
     building tool as the build menu does (`_build`, `TearingTool`, buildings of the
     current tier from `BuildTab`); a click elsewhere, Esc or another right click close
     it; elsewhere a right click stays as it is (ships move). Keep it inside the window
     and off the HUD (check with real mouse clicks, see the minimap buttons), tooltips
     in every language. About 1-1.5 days; a radial menu later if it proves useful.
   - Done: input resources in the production overview lead to their producers
     (select the nearest own one, cycling; or start building one), tooltip says how.
   - Done: mines off their deposit name the deposit they need; a build dropped when
     the command runs (resources used up meanwhile) tells the player why.
   - Done: choosing a map (free play, multiplayer "create game") sets the AI players /
     player limit to what the map is made for (`players_recommended`, "4-6" counts
     as 6); more players show a warning (singularity40 is a one-player map).
   - Done: all music tracks play equally loud (-14 LUFS): the game sets a gain per
     track from `content/audio/music/tracks.yaml` (also the titles), the files stay
     untouched. After adding a track run `development/measure_music_loudness.py`
     (needs ffmpeg; a unit test fails until then) and check its title.
   - Done: now and then seagulls fly over the sea in view (sometimes over land): 1-7
     in a loose group, flapping and gliding, with shadows on the water, calling once
     on the way; decoration only (not saved, own random, pauses with the game, flies
     on until out of sight). Graphics from development/render_bird.py (wings flapped in
     Blender, static CC-BY model).
   - Done: sailing ships show foam crests at the bow (attached to the hull, gone when
     the ship stops) and leave a short trail of foam that fades in place
     (`horizons/world/wakes.py`, on a WAKE layer between the water and the coast, so
     land and hulls cover it); decoration only like the seagulls, follows the game
     speed. Graphics from development/make_foam.py; hull sizes per ship in `HULLS`.
   - Done: ambient sounds of buildings follow the effects volume (they started at full
     gain whatever the slider said); the seagulls of warehouses and fishermen
     (`warehouse.ogg`) play at 35 %, every 60-120 s, and once per 45 s at most over all
     buildings (`AMBIENT_SOUNDS` in `horizons/component/ambientsoundcomponent.py`).
   - Done: the rotate buttons under the minimap can be clicked again (the container of
     the round buttons below lay over them); the side buttons of the mouse rotate the
     map like the rotate hotkeys (back: counterclockwise, forward: clockwise).
   - Done: the player switches tracks off on the Music page of the settings, or with
     hotkeys in the game and the menu: M plays the next track, N never plays the
     playing one again (setting `DisabledMusic`); a message names the track.
   - Music: new calm medieval tracks being chosen in `dist/music/` (credits in
     `dist/music/CREDITS.txt`).
   - Wishes from the code's TODOs: logbook loses the last line of a message
     (#535), more than 12 units in the multi-selection, finished-production icon
     for every produced resource, a ship next to several warehouses uses only the
     first, a real music playlist (`horizons/engine/sound.py`).
   - Warnings when a production chain runs short (e.g. tools).
   - Better trade route overview.
   - Autosave: show the time of the last autosave in the pause menu.

5. **Look of the game**
   - Done: clearer water, turquoise shallows and soft surf (`development/make_water.py`,
     style 'mix', from the original tiles); animated waves and foam on the beach
     tiles (`ts_beach-shallow-waves0`, doc/coastal-animation.md, UH_COAST_ANIMATION=0
     switches it off).
   - Known: without atlases (GUI tests only) animated beach tiles are drawn half a
     cell off in some rotations; the game uses atlases and is not affected.
   - Done: deeper, darker water away from the islands
     (`horizons/world/depthshading.py`, drawn by the new FIFE ShadeRenderer as one
     vertex-coloured mesh, no seams; UH_DEPTH_SHADING=0 switches it off).

   - Trying (branch feat/fox): new animals from 3D models, rendered by
     `development/render_unit.py` in Blender (`development/get_blender.sh`). Fox
     (Quaternius, CC0) and rabbit (Sherkiz, CC-BY 3.0) are species of their own: own
     speed, offspring of the same species, 45/40/15 % of the animals on a new map and
     of the room on an island, extinct species come back every 2 minutes (also in
     old saves). Hunters take rabbits (half the meat of a deer), not foxes, and carry
     a rabbit home in the hand (`development/make_hunter_rabbit.py`).
     A full animal no longer starves and keeps digesting when it can't carry more
     meat; animals die of old age (deer 30-45, fox 25-35, rabbit 20-30 game minutes;
     savegame revision 78 stores it). Appetite: deer 1 food per 45 s, fox per 60 s,
     rabbit per 90 s. `tests/game/long/test_wild_animal_population.py` (--long-tests,
     ~2 min) simulates an hour on four random maps.
   - Next for animals: fox hunting rabbits, fur as a resource.
   - To discuss: maybe too many animals on an island now (45/40/15 % of the room;
     the user is not sure yet). Look at a played island and the population test before
     changing the numbers.
   - Trying (branch new-trees, 2026-11-16, priority): new trees and grass from two CC0
     packs by the same author on OpenGameArt, "Isometric Trees" and "Stylized Grassland
     Tileset" (same 2:1 camera, one tile = 6x6 Blender units). Trees rendered from the
     pack's .blend by `development/render_tree.py` (unzipped to external/oga-trees/,
     not in git), at first next to the old trees. Then the grass, as the old grass looks
     the same everywhere: replace all grass tiles at once (the new ones are flat, the old
     ones have an earth rim), transitions to the beach generated from the pack's tiles
     with soft edges. The pack also has cliffs and rocks (see cliff coasts below).
   - Proposal (2026-11-16): sharper buildings rendered again from their Blender sources.
     github.com/unknown-horizons/gfx holds 310 .blend files (CC-BY-SA 3.0 per artist
     folder; some folders have no licence file: check first) for nearly every building of
     every tier, ships and people. They open in Blender 4.5 with intact geometry and the
     game's camera, but the materials are Blender Internal: textures are lost, a re-render
     looks like clay. Per building: new node materials (e.g. CC0 Poly Haven wood, plaster,
     roof textures), one light and shadow for all, render at 2x. The engine must then show
     2x images (scaled down at zoom 1, sharp when zoomed in; likely a FIFE patch). Weeks
     of work in all (1-3 hours per building, 80-100 buildings and variants): a pilot with
     one simple building first, then tier by tier (sailors and pioneers first).
   - Idea (later): trees swaying in the wind. A loop of 8-12 frames (2-3 s) of the
     grown tree rendered by `render_tree.py` (the leaf clusters are separate objects:
     swing each with its own phase, bend the trunk a little); random start and speed
     per tree like the fish. Risks: 1-2 px look like wind, more looks like jitter; about
     800 images (~40 MB of video memory) and thousands of animated instances on a big
     map (measure). Growth stages can stay still.
   - Idea (later, own branch after the trees): light clouds when zoomed out. Generated
     cloud images (noise) drifting on the SKY layer, opacity rising as the zoom goes
     from ~0.5 to 0.25 (at most 30-40 %), none when zoomed in. Clicks must go through
     them (check picking skips the SKY layer, as for the seagulls); overlapping
     translucent sprites may need the ShadeRenderer (see deep water). Start with cloud
     shadows on the ground (dark patches moving over the islands, at every zoom),
     then add the clouds themselves on the same system.

6. **Balance and content**
   - Prices, production rates, inhabitant needs.
   - Land grab with lookouts: a lookout costs only 50 gold and 2 boards (5 gold
     upkeep), takes one tile, is available from the first tier (sailors) and claims a
     radius of 12 tiles. A chain of them, built in a few seconds, claims a huge part of
     an island (also against AI players) without any use for that land. To fix: e.g.
     a much higher price or upkeep, a cost that grows with the number of lookouts, a
     smaller radius, needing a road connection to the settlement, or claiming only
     land next to used land. Check how the AI uses lookouts before changing it.
   - New scenarios and maps (data only, no engine changes).
   - More open sea (to discuss, 2026-11-15). Share of the water more than 15 / 25
     tiles from any land (15 is the pirate's safe zone around warehouses, 25 his
     roaming distance from them; the real share is higher while islands are
     unsettled): quattro, triple, full-house, rouver 33-43 % / 13-23 %;
     fight-for-res 35 % / 13 %; random 150 tiles 50 % water (the default)
     29-35 % / 8-14 %, 60 % water 44-51 % / 20-32 %, 70 % 59 % / 36-40 %;
     random 200 and 250 tiles with 50 % water only 20-24 % / 5-9 %, as they
     place more islands of the same size, not wider gaps. So more water, not a
     bigger map, gives open sea. Mind the long ship paths (see Performance) and
     the AI's settlement search on big maps.
     Keeping the land: the default (150, 50 %, islands 50) has ~9 300 land tiles in
     7-9 islands; 200 tiles, 60 % water, islands 70 has ~13 500 in 5-7 islands with
     48-54 % / 27-32 % open sea; 200, 65 %, islands 70 ~11 700 in 4-5 islands,
     60-64 % / 40-45 %. About 35 000 sea tiles instead of 19 000: long ship path
     searches take about twice as long.
   - Cliff coasts, proposed 2026-11-15 (not built; a bigger step of its own). Part of
     each island's coast (e.g. 30-50 %) is high cliffs instead of beach, so the coast
     itself defends a settlement: nothing is built on the cliffs, no ship lands there,
     and a ball flies straight from the ship to its target and hits the cliff when it
     passes over one, so buildings behind cliffs are safe from ships low on the sea;
     a ship has to find a gap to fire through. Beaches stay where the warehouse and the
     fishermen are (ships must land). The random map generator places the cliffs;
     the AI prefers such coasts for settlements and puts its towers at the gaps
     (TowerEvaluator). Work, largest first: cliff tiles in 4 rotations with straight
     pieces, outer and inner corners and joins with beaches (Blender, as the animals,
     or a script, as the waves and foam); the generator; the rules (a line-of-fire check
     in Weapon.fire / on_impact, buildability, landing); the AI. Plan: the rules and
     the generator first with plain stand-in tiles (e.g. darker rock) to see whether
     it makes the game better; the art only when it does. Old savegames and maps keep
     their coasts; only new random maps get cliffs.
     Cheaper alternative with a similar effect: reefs, shallow water with rocks along
     part of the coast that ships cannot enter, so they cannot come near enough to
     reach the buildings behind. Only water art is needed, but there is no line of
     fire to play with.

## Upstream issues

Checked the open upstream bug/crash issues against this fork (2026-11-08).
Fixed here: #2306 (hotkeys on cancel), #997 (unhappy settlers upgrading),
#2263 (savegames carry their map), #1627 (ranges after deselecting),
#1291 (normal cursor over gui widgets), #1987 (savegames get new production lines).
Not reproducible here: #2741, #2859, #2909 (X11; Wayland touchpad unchecked),
#1545, #970, #2191, #2730 (the update check now asks the fork's GitHub
releases), #1687 (multiplayer saving is disabled).
To check by hand: #641, #1548; art/design: #645, #816, #1258, #993; multiplayer: #1638, #1639.

## Performance

- First optimizations: carriers share up to 256 road paths per island, including
  failed searches, discarded on every road construction/removal. These are paths,
  not cached construction permissions. The open-sea point-to-point shortcut checks
  every step against current water and ship obstacles; fishing boats with weighted
  beach edges keep A*. The A* loop itself keeps the original path selection with
  fewer allocations. Reproducible benchmark and exact reference-path checks:
  `tests/game/long/test_pathfinding_performance.py` (opt in with `--long-tests`).
  Remaining work is total simulation cost and rare obstructed sea searches; these
  changes do not promise smooth 20x on every save or machine.

- Long ship paths make the game stutter: one search over the whole sea (about
  19 000 tiles) takes 18-30 ms, more than a frame at 60 FPS. It happens every few
  minutes when the trader sends a ship to a random warehouse
  (`trader.py:send_ship_random_warehouse`) and when the AI looks for a place for a
  new settlement (`foundsettlement.py`). Measured on 2026-11-12 in AI games (seed 6,
  45 minutes). Ideas: remember ship paths between warehouses, compute a long path
  over several ticks, or search coarse blocks of sea first.
- Failed path searches on land (measured 2026-11-12, two AI games of 45 minutes):
  about a third of the land searches find no path, but with diagonal moves more
  than 99 % are refused before searching (cheap, 0.25 s in total). Searches along
  roads that exhaust the road network cost 1.77 s in total, nearly all from
  warehouse carriers choosing a job (`collector.py:get_best_possible_job`), which
  search again and again for buildings without a road connection. Possible saving:
  remember unreachable targets until the roads change. Low priority, no stutter.
  The measuring tool is kept in `dist/tools/pathfinding-profile/` (not in git).
- Ships make small detours, e.g. into a little bay and out again (seen
  2026-11-14): the pathfinder counts a diagonal step like a straight one, but a
  ship needs 17 ticks for a diagonal tile and 12 for a straight one, so paths
  with needless diagonals count as "as short". Fix: cost a diagonal step about
  1.41 and estimate with the octile distance (exact on open water, and the
  euclidean estimate would then never overestimate); measure the long ship
  searches before and after.
- Known and accepted: with diagonal steps the pathfinder estimates the remaining
  way with the euclidean distance, which overestimates diagonals, so a path is
  not always the shortest (in about 0.3 % of small test grids, one step longer).
  The exact estimate (steps, Chebyshev distance) made the slow ship searches twice
  as slow for 0.2 % shorter paths, so it was dropped.

## Maintenance

- Merge upstream changes of UH and fifengine from time to time.
- Lint/type debt: full `ruff check` and `mypy` are informational only for now.
- Multiplayer works in the player's own network: "Host on this computer" starts the
  game's server (`horizons/network/localserver.py`), the others join with its
  address; the package carries pyenet (`development/build_pyenet.sh`). No public
  server (maybe later, if there is interest). Open: saving MP games (#1687), a game
  that survives a player leaving, a test between two real computers.
