Changelog
=========

What changed in To The Unknown compared to
[Unknown Horizons](https://github.com/unknown-horizons/unknown-horizons) 2019.1
and its later development. The history of Unknown Horizons itself is in
[doc/CHANGELOG.md](doc/CHANGELOG.md).

## The FIFE version (no releases; the game goes on in Godot)

### HD art

- Double resolution pictures for nearly everything on the map: the buildings of
  every tier, the ships (huker, frigate, pirate ships, the free trader's brig),
  trees, rocks, mushrooms and deposits, deer, foxes, rabbits, chickens and the
  other farm animals, grass, beach sand, coast and water, roads and walls, the
  status icons and the effects of sea combat. They are rendered in Blender, from
  the Unknown Horizons models where they exist and from free (CC0 or CC BY) models
  where they do not; the scripts are `development/render_hd_*.py`, every model and
  where it comes from is in [doc/art-sources.md](doc/art-sources.md), the
  licences in [doc/LICENSE](doc/LICENSE).
- People and workers are new figures, made from CC0 models by Quaternius with
  clothes for every tier and tools for every trade; their steps match how fast they
  walk. The lumberjack carries a log home on his shoulder, the hunter a roe across
  his shoulders or a hare in his hand, held with their hands.
- The Settlers' and Citizens' defense towers stand on a low stone plinth in trodden
  earth with stones and grass, no longer bare on the meadow.
- Every tree has a short gust of wind (the Godot game plays it now and then; this
  FIFE version does not).

### Sea and coast

- Clearer water with turquoise shallows near the islands and darker, deeper water
  further out. The depth shading is drawn as one smooth surface, without seams
  between the map cells (`UH_DEPTH_SHADING=0` switches it off).
- Animated waves and foam rolling onto the beaches (`UH_COAST_ANIMATION=0`
  switches it off).
- Now and then seagulls fly over the sea in loose groups of one to seven,
  flapping and gliding, with shadows on the water and a call on the way. Some
  flocks cross the land.
- Sailing ships push foam crests at the bow and leave a short trail of foam
  that fades behind them.

### Sea combat

- A flash with splinters where a ball hits, a column of water where it falls into the sea, rising early and
  leaving ripples, with hit and splash sounds; powder smoke at the side of the
  pirate ship when it fires (it has no firing animation); a horn call when you
  order an attack.
- A destroyed ship heels over and goes under behind a soft, rippling waterline
  with broken foam; rings linger on the water after the masts are gone, with
  splashes and the sound of breaking wood.
- A damaged ship sails slower (down to half speed) and is repaired at a
  warehouse of its owner, but not right after a hit. Pirate ships mend at sea
  while they don't fight.
- Cannons do less damage, so fights last long enough to react; only the ship
  hit takes the full damage, ships next to it a part.
- A chasing ship follows a target that sails off; fishing boats keep off other
  ships and the beach.
- Warships sail up to about 9 tiles from their target before opening fire,
  instead of firing from the edge of the cannon range; quieter, fewer splashes.
- Balls scatter more the further they fly: from close by every ball hits, from
  the edge of the cannon range less than a third.
- Computer players build warships: a small guard for their settlements, more
  when they see hostile warships near their islands, and in a hurry when they
  are attacked or lose a ship, as many as their settlements can support. From
  the citizens on they cast their own cannons.
- Trading ships flee when shot at: to their own warehouse if it lies away from
  the attacker, else straight away from it, and take up their trade route or
  order again once nobody chases them, but do not sail back while a hostile
  warship lies at the warehouse they are heading for. The trading ship (huker) is a little
  faster than a warship, so it can get away. A game saved during a flight goes
  on with it after loading.
- The pirate is at war with everybody and hunts lone trading ships on the open
  sea. Near any warehouse ships are safe, and he lets a ship go that a warship
  guards, after a minute of chasing, or when he is badly damaged; then he sails
  home to mend. He does not attack warships, but answers one that attacks him
  while he is in good health. The pirate no longer has a Diplomacy tab.
- The warehouse defends itself: two built-in cannons (no cannons in stock needed)
  fire at warships at war with its owner, the pirate too, within about 12 tiles.
  Ships can damage it but not destroy it; badly damaged it falls silent until it
  is mended. Trading ships and ships not at war are left alone.
- Cannon balls damage the buildings of enemies (before, buildings could not be
  hit at all), never your own or those of a third player, and never fields,
  trees or resource deposits. A damaged building mends itself once it is no
  longer under fire; one shot down leaves rubble for five minutes, which can be
  built over or torn down (a mine or pit gives its deposit back instead). A
  health bar shows over your own buildings for a few seconds after a hit, over
  a building your ship attacks for as long as it does, and over a damaged
  building while it is selected; enemy buildings hit by misses show none. You are told when your buildings come under
  fire, when one is shot down and when a warehouse falls silent. Warships
  attack buildings only when ordered to.
- Only what cannon balls can damage can be attacked: no longer fields,
  deposits, roads or the main square (an open square, which balls never
  damaged; the health bars seen when attacking it were those of the buildings
  around it).
- Warships keep out of the reach of enemy warehouses and towers by themselves:
  they do not take on targets under those guns, and one shot at while lying
  still or attacking by itself gives up, pulls back just out of reach and holds
  that place (it no longer sails back under the guns after a chase). A move or
  an attack you ordered goes on.
- Cannon balls hitting land throw up earth dust; hits on a building scatter
  timber and stone, with the sound of a hit on a ship (both are wood). A
  building shot down fades beneath a cloud of dust, revealing broken beams and
  masonry in the rubble, with a collapse sound. That and a ship going down play
  at the normal speed also when the game runs faster (a pause stops them); the
  sounds of a fight do not pile up in a fast game.
- Computer players keep building after their settlement was shelled: blocked
  road tiles and land lost with a shot-down storage tent no longer stop them.
- When your ship is attacked you get a message (a click on it looks at the
  ship), and a ship's bell rings when your ships or buildings come under attack,
  unlike the horn of your own attack order. A ship's health bar now pops up when
  it is hit, as intended.
- Fixed: a tower stopped firing at a ship that had sailed out of its reach and
  came back (the warehouse did not have this problem).
- Fixed: a tower kept firing at a ship after peace was made; a loaded warship
  without a stance pulled back from shore guns by itself; many ships sinking at
  once could pass the limit of effects shown.
- The wooden tower is tougher (3000 health instead of 1000) and, like the
  warehouse, fires at warships and soldiers only, not at trading ships.
- Computer players at war (with another player, or just attacked, by the pirate
  too) build two wooden towers on the coast of each settlement once they have
  the cannons: by their buildings that the warehouse's cannons do not reach, and
  where they saw hostile warships or were hit in the last minutes. What they lack
  for a tower (tools, boards, cannons) goes to the top of their buy list.
- Fixed: a ship repaired a second time could crash the game.

### Animals

- Fox and rabbit live on the islands next to the deer, each a species of its own
  with its own speed and offspring. Species that died out come back after a
  while, also in old savegames.
- Hunters take rabbits (half the meat of a deer), but not foxes, and carry a
  rabbit home in the hand instead of a deer on the shoulders.
- Animals grow old and die of old age; a full animal no longer starves. A rabbit
  eats less than a deer, a fox in between.

### Sound and music

- All music tracks play equally loud; the files themselves stay untouched.
- Tracks can be switched off on the Music page of the settings, or with hotkeys in
  the game and in the menu: `M` plays the next track, `N` never plays the current
  one again.
- Ambient sounds of buildings follow the effects volume; the seagulls at
  warehouses and fishermen are quieter and rarer.

### Tutorials

- A second tutorial, "Tutorial 2: At sea" (English for now): build ships at a boat
  builder, settle a second island, connect both with a trade route, build a
  frigate and sink the pirate.
- The scenario list shows names ("Tutorial 1: Basics",
  "Tutorial 2: At sea", "The Unknown") instead of file names.
- `--start-scenario` finds scenarios with an underscore in their name (such as
  The_Unknown) and no longer refuses a name that starts another one.

### Interface

- Text fields show a blinking caret, also at the start of an empty field, where
  it used to sit on the border (fifechan patch, FIFE patch 0013).
- A modern main menu; "Continue" loads the newest savegame. Dialogs, tooltips
  and messages are flat cards sized to their text.
- A light or dark look for the menus and dialogs (Settings, Appearance), shown
  at once and kept only when confirmed; OK, cancel and reset buttons sit in the
  same place in every dialog. The pause menu dims the game behind it.
- The game asks to save before leaving a singleplayer game.
- Clicking an input resource in a production overview leads to the buildings
  producing it, or starts building one.
- A mine off its deposit names the deposit it needs; a build that could not be
  finished tells why.
- Choosing a map sets the number of AI players to what the map is made for.
- The rotate buttons under the minimap work again; the side buttons of the mouse
  rotate the map.
- Free play no longer lists the development and test maps.
- Text fields show a plain text cursor instead of an arrow with a caret.
- Multiplayer in your own network: "Host on this computer" starts the game's own
  server and goes straight to choosing the map; the other players join with that
  computer's address and come straight into the host's lobby. The game says
  that there are no public servers. The Linux package brings the network library
  (pyenet). Multiplayer games still can't be saved, and a game ends when a player
  leaves.

### Performance

- Warehouse carriers share a bounded cache of successful and failed road searches.
  Building or removing a road clears it; cached paths contain only coordinates and
  each carrier receives its own copy. This cache stores no construction permissions.
- Point-to-point sailing across clear open water skips the A* search. Obstructed
  routes and weighted fishing-boat routes keep the normal search.
- A* uses less bookkeeping while preserving movement costs, neighbour ordering and
  the resulting paths. An opt-in AI-war benchmark compares it with the branch base.

### Fixes

- The game crashed when a dialog opened from the pause menu was closed, e.g.
  Escape in the load game dialog (a bug in the engine: FIFE fork patch 0014).
- A screenshot (S) is no longer sometimes an empty image: it is taken from the
  finished frame (FIFE patch 0012).
- Open Unknown Horizons issues: unhappy settlers no longer collect upgrade
  material (#997), normal cursor over the interface while a tool is active
  (#1291), building ranges stay highlighted while selected (#1627), savegames get
  new production lines (#1987), savegames carry their map (#2263), cancelling the
  settings undoes hotkey changes (#2306).
- No dark or flickering lines between ground tiles and along moving sprites when
  zoomed, on HiDPI displays or with Intel graphics.
- Animations with ten or more frames play in the right order; units show their
  idle animation after arriving.
- Autosave never opens the save dialog and reports a failure only once, and
  does not save while the game is paused.
- The mouse wheel over a menu or dialog in the game scrolls it and no longer
  zooms the map behind it.
- A save that fails halfway keeps the previous savegame; a savegame whose map
  was deleted or renamed loads from the copy of the map it carries.
- The tearing tool asks about buildings outside the range before tearing.
- Switching sound off also silences the ambient sounds of buildings; the
  seagulls of many warehouses no longer call all at once when a game is loaded.
- Units no longer take a detour when the pathfinder found a shorter way to a
  tile it had already seen.
- The random map preview leaves no temporary files or processes behind.
- Trade routes no longer create goods when a ship carries more than the route
  asks for, and a route waiting at a warehouse goes on after loading a game.
- The tab of a resource deposit shows its ranges every time it is opened; an
  ended game no longer leaves some of its objects in memory.
- The scenario list works when the system has no language set; a broken game
  data file reports its real error and the file it is in.
- Text fits the panels on scaled displays; the loading screen is centered.

### Engine and platform

- Runs on FIFE 0.5 with SDL3 and Python 3.13, on Wayland and HiDPI displays.
- A self-contained Linux package that brings its own Python and engine.
- Own name and logo (a ship sailing towards the setting sun), own settings and
  savegame directories; those of Unknown Horizons are copied on the first
  start. Release builds look for new releases on GitHub.
