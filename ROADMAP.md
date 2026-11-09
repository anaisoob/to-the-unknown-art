# Roadmap (local fork)

Unknown Horizons on FIFE 0.5 (fifengine `main`, SDL3), developed locally on the
`local/main` branches of this repository and of `external/fifengine`. Nothing is
sent upstream; upstream changes are merged in when useful.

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
   - Collect logs from real games (`~/.config/unknown-horizons/log/`).

3. **Military and combat**
   - Barracks: more than the swordsman (the scout production line is an empty
     placeholder).
   - Ground combat and its use by the AI.

4. **Quality of life**
   - Done: input resources in the production overview lead to their producers
     (select the nearest own one, cycling; or start building one), tooltip says how.
   - Warnings when a production chain runs short (e.g. tools).
   - Better trade route overview.
   - Autosave: show the time of the last autosave in the pause menu.

5. **Balance and content**
   - Prices, production rates, inhabitant needs.
   - New scenarios and maps (data only, no engine changes).

## Upstream issues

Checked the open upstream bug/crash issues against this fork (2026-11-08).
Fixed here: #2306 (hotkeys on cancel), #997 (unhappy settlers upgrading),
#2263 (savegames carry their map), #1627 (ranges after deselecting),
#1291 (normal cursor over gui widgets), #1987 (savegames get new production lines).
Not reproducible here: #2741, #2859, #2909 (X11; Wayland touchpad unchecked),
#1545, #970, #2191, #2730 (dev builds; a release of the fork must not point to
the upstream update check), #1687 (multiplayer saving is disabled).
To check by hand: #641, #1548; art/design: #645, #816, #1258, #993; multiplayer: #1638, #1639.

## Maintenance

- Merge upstream changes of UH and fifengine from time to time.
- Lint/type debt: full `ruff check` and `mypy` are informational only for now.
- Multiplayer (known desync issues) is last.
- `run_uh.bat` shows as modified because of line endings; restore it with
  `git checkout run_uh.bat`.
