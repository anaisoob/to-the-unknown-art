[![To The Unknown](/content/gfx/uh.png)](https://github.com/anaisoob/to-the-unknown)
============================================================

_To The Unknown_ is a 2D real time strategy simulation with an emphasis on
economy and city building. Expand your small settlement to a strong and
wealthy colony, collect taxes and supply your inhabitants with valuable goods.
Increase your power with a well balanced economy and with strategic trade and
diplomacy.

It is a fork of [Unknown Horizons](https://github.com/unknown-horizons/unknown-horizons),
the open source economy and city building game, running on the latest
[FIFE engine](https://github.com/fifengine/fifengine) (0.5, SDL3).

This is a vibe-coding project: the changes are written with AI assistance
(Claude) and directed and play-tested by me. My goal is simply to give this
game a successful continuation. All credit for the original game, its art and
its music goes to the Unknown Horizons team (see Credits in the game and
[AUTHORS.md](doc/AUTHORS.md)).

To The Unknown is not affiliated with the Unknown Horizons project. Please
report problems here, not to Unknown Horizons:
<https://github.com/anaisoob/to-the-unknown/issues>.

## What is different from Unknown Horizons

- Runs on FIFE 0.5 with SDL3, Python 3.13, Wayland and HiDPI displays.
- A modern main menu, dialogs, tooltips and messages; "Continue" loads the last
  savegame; the game asks to save before leaving.
- Many fixes, among them open Unknown Horizons issues (#997, #1291, #1627,
  #1987, #2263, #2306); savegames carry their map.
- Clicking an input resource in a production overview leads to the buildings
  producing it.

The full list is in the git history and in [ROADMAP.md](ROADMAP.md).

Settings and savegames live in their own directories (`~/.config/to-the-unknown`,
`~/.local/share/to-the-unknown`). On the first start, those of Unknown Horizons
are copied there, so you can continue your games; the originals stay untouched.

## Installation (Linux)

Download `to-the-unknown-<version>-linux-x86_64.tar.gz` from the
[releases](https://github.com/anaisoob/to-the-unknown/releases), unpack it
anywhere and run `./to-the-unknown`. It brings its own Python and engine and
needs only what every desktop Linux has (glibc, OpenGL, X11 or Wayland,
ALSA/PulseAudio/PipeWire).

## Building from source

```bash
development/build_fife.sh            # FIFE with our patches, under external/
source development/fife_env.sh
uv run python run_uh.py              # run from the source tree
development/package_linux.sh         # self-contained tarball in dist/
```

The engine is fifengine at the commit in `development/fife-patches/BASE` plus
the patches in that directory; the result is also published as
<https://github.com/anaisoob/fifengine> (branch `local/main`).

## Multiplayer

There is no public multiplayer server for To The Unknown, and it does not use
the one of Unknown Horizons. Run `run_server.py` on a machine all players can
reach and start the game with `--mp-master <host>:2002` (the default is
`localhost:2002`).

## License

This game is free software under the [GNU General Public License, version 2 or
later](doc/licenses/GPL), like Unknown Horizons. The licenses of music,
artwork, sounds and fonts are listed in [doc/LICENSE](doc/LICENSE). The logo is
the Unknown Horizons logo (CC-BY-SA 3.0) with the new name.
