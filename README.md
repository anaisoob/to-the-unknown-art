[![To The Unknown](/content/gfx/ttu.png)](https://github.com/anaisoob/to-the-unknown)
============================================================

> **This repository is not the game you download.** To The Unknown is now made
> with Godot: <https://github.com/anaisoob/to-the-unknown> has the game, its
> downloads and its bug reports. This repository keeps the history of the FIFE
> version it grew out of, and the source of its art: the HD pictures, the Blender
> scripts that render them (`development/render_hd_*.py`) and where every model
> comes from ([doc/art-sources.md](doc/art-sources.md)). The FIFE version is no
> longer developed (December 2026) and gets no releases and no support; new art is
> made in the Godot repository.

_To The Unknown_ is a 2D real time strategy simulation with an emphasis on
economy and city building. Expand your small settlement to a strong and
wealthy colony, collect taxes and supply your inhabitants with valuable goods.
Increase your power with a well balanced economy and with strategic trade and
diplomacy.

It is a fork of [Unknown Horizons](https://github.com/unknown-horizons/unknown-horizons),
the open source economy and city building game, running on the latest
[FIFE engine](https://github.com/fifengine/fifengine) (0.5, SDL3).

To The Unknown is mostly vibe-coded: the changes are written with AI
assistance, while I decide what to change and play-test the result. My goal is simply to give this
game a successful continuation. All credit for the original game, its art and
its music goes to the Unknown Horizons team (see Credits in the game and
[AUTHORS.md](doc/AUTHORS.md)).

To The Unknown is not affiliated with the Unknown Horizons project. Please
report problems here, not to Unknown Horizons:
<https://github.com/anaisoob/to-the-unknown/issues>.

![The coast: shallow and deep water, waves on the beach, ships at the warehouse and a pirate](doc/screenshots/coast.jpg)

## What is different from Unknown Horizons

- **HD art:** buildings, ships, trees, animals, people, ground and icons at
  double resolution, rendered in Blender from the Unknown Horizons models and
  free models (sources in [doc/art-sources.md](doc/art-sources.md)); the people
  are new figures made from CC0 models.
- **Sea and coast:** turquoise shallows near the islands and darker, deeper
  water further out; waves and foam rolling onto the beaches; sailing ships
  push foam at the bow and leave a short wake; now and then a flock of seagulls
  flies over the sea.
- **Sea combat:** flashes and splinters where a ball hits, columns of water and
  ripples where it misses, powder smoke at the pirate ship's cannons, with sounds
  and a horn call when you order an attack; a sinking ship heels over and goes under
  a rippling waterline, leaving rings of foam. Damaged ships sail slower and are
  repaired at their own warehouses, pirate ships mend at sea; fights last longer,
  so there is time to react. Trading ships flee from warships, the pirate hunts
  lone traders, and computer players build and keep a navy.
- **Coastal defence:** the warehouse fires at hostile warships with two built-in
  cannons and can be silenced but not destroyed; wooden towers are tougher.
  Ships can shell buildings: they mend themselves, or are shot down in a cloud
  of dust and leave rubble for a while. A ship's bell and a message tell you
  when you are attacked. Warships keep out of enemy shore guns unless ordered,
  and computer players at war build towers on their coasts.
- **Animals:** fox and rabbit live on the islands next to the deer, with their
  own offspring; animals grow old, and hunters bring in rabbits too.
- **Sound:** all music tracks play equally loud, and tracks you don't like can
  be switched off; ambient sounds follow the effects volume.
- **Tutorials:** a second tutorial, "Tutorial 2: At sea" (English for now): build
  ships, settle a second island, set up a trade route and sink the pirate.
- **Interface:** a modern main menu with "Continue", new dialogs, tooltips and
  messages; the game asks to save before leaving; an input resource in a
  production overview leads to the buildings producing it.
- **Fixes:** many, among them open Unknown Horizons issues (#997, #1291, #1627,
  #1987, #2263, #2306); savegames carry their map.
- **Platform:** FIFE 0.5 with SDL3, Python 3.13, Wayland and HiDPI displays.

New to the game? [doc/PLAYING.md](doc/PLAYING.md) explains how to play.
Everything that changed is in [CHANGELOG.md](CHANGELOG.md), plans in
[ROADMAP.md](ROADMAP.md).

![A town of citizens by the sea](doc/screenshots/city.jpg)

![The main menu](doc/screenshots/main-menu.jpg)

Settings and savegames live in their own directories (`~/.config/to-the-unknown`,
`~/.local/share/to-the-unknown`). On the first start, those of Unknown Horizons
are copied there, so you can continue your games; the originals stay untouched.

## Installation

There are no downloads of this FIFE version. Play To The Unknown from
<https://github.com/anaisoob/to-the-unknown/releases>.

## Building from source

```bash
development/build_fife.sh            # FIFE with our patches, under external/
source development/fife_env.sh
uv run python run_ttu.py              # run from the source tree
development/package_linux.sh         # self-contained tarball in dist/
```

The engine is fifengine at the commit in `development/fife-patches/BASE` plus
the patches in that directory; the result is also published as
<https://github.com/anaisoob/fifengine> (branch `to-the-unknown`, archived).

## Multiplayer

Multiplayer works within your own network for now. One player chooses
Multiplayer → "Host on this computer"; the game starts its own server and shows
the address the others join with. A firewall on that computer has to let UDP
port 2002 through. There are no public servers; they may come if there is enough
interest. Multiplayer games can't be saved yet, and the game ends for everyone
when one player leaves.

A server can also run on its own: `python run_server.py -p 2002 0.0.0.0`.
When running from source, build the network library first with
`development/build_pyenet.sh` and install it with
`uv pip install external/pyenet/dist/enet-*.whl`.

## License

This game is free software under the [GNU General Public License, version 2 or
later](doc/licenses/GPL), like Unknown Horizons. The licenses of music,
artwork, sounds and fonts are listed in [doc/LICENSE](doc/LICENSE).
