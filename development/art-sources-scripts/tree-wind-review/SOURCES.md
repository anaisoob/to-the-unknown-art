# Birch and spruce gust previews

The original Blender Internal scenes are by Fabian Riedel / Kaschte, from
`kaschte/trees/trees.zip` in the [Unknown Horizons graphics repository](https://github.com/unknown-horizons/gfx).
The source scenes, adaptations and derived images retain the project's
[CC BY-SA 3.0 license](https://creativecommons.org/licenses/by-sa/3.0/).

| Tree | Scene in `external/uh-gfx/trees/` | SHA-256 |
| --- | --- | --- |
| `as_birch0` | `oa_tree_birch_1.blend` | `647b6aa9ce5f61908f47bed97e8469a32beffa2982ad2673ddc375f5def7ae8d` |
| `as_spruce0` | `oa_tree_spruce_1.blend` | `44c925d2f0a32436cea4888f46a0ba7f6eddb6eb55bae2a88889fb02346d6159` |

Render from the Unknown Horizons checkout:

```sh
render_gust() {
  tree="$1"
  source_scene="$2"
  external/blender-2.79b-linux-glibc219-x86_64/blender -b -noaudio -t 4 \
    --factory-startup --disable-autoexec --python-exit-code 1 \
    "external/uh-gfx/trees/$source_scene" \
    --python external/uh-gfx/maple-wind-review/render.py -- --tree "$tree" &&
  .venv-container/bin/python external/uh-gfx/maple-wind-review/compare.py --tree "$tree"
}
render_gust as_birch0 oa_tree_birch_1.blend
render_gust as_spruce0 oa_tree_spruce_1.blend
```

The renderer preserves the canvas and tree registration used by the mature
HD stills. The same wind field deforms each tree's wood and foliage, with
independent flutter about the edges of leaf and needle cards. The spruce
has a stiffer stem and less flutter. Every root keeps its original position.
Each gust contains 22 native 256×320 RGBA frames per heading, each lasting
80 ms. The GIF displays the four still/animated pairs and adds a 1.1-second
idle pause after the gust.
