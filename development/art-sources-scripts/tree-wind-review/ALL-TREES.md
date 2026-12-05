# Mature HD tree gusts

`catalog.py` maps every action set in `content/objects/buildings/tree.yaml` to
its review name and model. The same 1.76-second gust format is used for 15
mature trees. Every tree has 22 transparent native frames at 80 ms, covering
45°, 135°, 225°, and 315°. Each begins and ends with the exact installed
`idle_full` image. The canvas and registration are inherited per set, including
the 256×320 legacy, 256×288 Tevy, and 192×256 Poly Haven canvases. The growing
stages and game assets are outside this review.

## Sources and motion

- Fabian Riedel / Kaschte's original Unknown Horizons Blender Internal scenes
  are archived in `external/uh-gfx/trees`. See `SOURCES.md`, the maple review
  source note, and the attribution in `doc/LICENSE`. Adaptations and images
  retain CC BY-SA 3.0. The four additional legacy trees are rendered directly
  at every timeline frame from their editable animations in Blender 2.79b.
- Rob Tuytel and Rico Cilliers' CC0 Poly Haven Fir Tree 01 and Pine Tree 01,
  and the CC0 Island Tree 02, are in `external/polyhaven`. The fuller fir
  keeps its installed foliage-layer modifier. See `doc/LICENSE` for credits.
- `external/tevy` contains the CC0 Tevy beech, horse chestnut, sugar maple,
  and gray alder, plus source hashes and decoding details. Their artwork
  shares views where the installed images share the same pose. The two
  supersampling settings found in the installed Tevy stills are recorded in
  the catalog and reproduced for each heading.
- For the eight Cycles sets, `render_cycles.py` uses the project's original
  camera, shading and mesh import routines, with added wind shape keys.
  Seven poses per heading are rendered from the Blender scene. `bake_cycles.py`
  places the final still and fills intermediate frames with bidirectional
  optical flow on premultiplied RGBA. Keyframes, exact endpoint images, and
  editable scenes are retained. The scene itself has the complete 22-frame
  shape-key animation and can also render every frame with `--frames`.

## Regenerate from the project root

For the additional legacy sets, render with the archived Blender scene selected
in `catalog.LEGACY`. For example:

```sh
external/blender-2.79b-linux-glibc219-x86_64/blender -b -noaudio -t 4 \
  --factory-startup --disable-autoexec --python-exit-code 1 \
  external/uh-gfx/trees/oa_tree_maple_2.blend \
  --python external/uh-gfx/maple-wind-review/render.py -- --tree as_maple1
```

Generate the Cycles sprites and verification GIFs:

```sh
.venv-container/bin/python external/uh-gfx/tree-wind-review/render_all_cycles.py
uv pip install --python .venv-container/bin/python \
  --target /tmp/ttu-tree-wind-py313 opencv-python-headless==4.11.0.86
PYTHONPATH=/tmp/ttu-tree-wind-py313 .venv-container/bin/python \
  external/uh-gfx/tree-wind-review/bake_cycles.py \
  as_tupelo0 as_tupelo1 as_tupelo2 as_alder_tevy_hd \
  as_fir_ph_a_hd as_fir_ph_b_fuller_hd as_pine_ph_a_hd as_broadleaf_ph1_hd

for tree_dir in content/gfx/terrain/trees/as_*; do
  .venv-container/bin/python external/uh-gfx/maple-wind-review/compare.py \
    --tree "${tree_dir##*/}" || exit
done
.venv-container/bin/python external/uh-gfx/tree-wind-review/overview.py
```

The GIF boards are in `dist/hd-buildings/screenshots/hd-vjetar/`. The overview
shows 45° and the individual boards show all four headings. Each GIF holds at
the original still between gusts. Rendered assets, the per-tree SHA-256
manifests, and editable Blender scenes are in the species directories here.
The first maple retains its own `external/uh-gfx/maple-wind-review/` directory.
