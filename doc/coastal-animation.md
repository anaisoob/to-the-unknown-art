# Coastal animation

The beach-to-shallow-water tiles use a 24-frame loop lasting approximately
3.84 seconds. Water shifts slightly towards the beach, and a broken foam crest
advances and fades. Straight edges and both corner shapes have all four rotations.
The open sea, tile geometry, alpha, and dry sand remain unchanged.

Each tile selects one of four phase variants based on its map coordinates,
without using simulation randomness. Variants share the same image frames in
different orders, so their phase differences survive loading and loop restarts.
The animation fades to the original static artwork
near tile boundaries, so tiles with different phases still meet without seams.
Only coastal tiles animate; ordinary ground keeps its static rendering path.

FIFE's existing animation system handles playback, including pausing with the
game. No renderer or HiDPI changes are required. Set `UH_COAST_ANIMATION=0` before
starting the game to compare against static coastal tiles.

The generated artwork is checked in under
`content/gfx/base/moderate/ts_beach-shallow-waves0`. To regenerate it from the
same originals as the current water palette, run from the repository root:

```sh
mkdir -p /tmp/coast-originals
git archive 36c33abf8 content/gfx/base/moderate/ts_beach-shallow0 \
  | tar -x -C /tmp/coast-originals
uv run --no-project --with numpy --with pillow python development/make_water.py \
  --animate-coast /tmp/coast-originals/content/gfx/base/moderate \
  content/gfx/base/moderate mix
```

Regenerate atlases afterwards using the usual build process. The generator needs
numpy and Pillow; playing the game does not add a numpy dependency.
