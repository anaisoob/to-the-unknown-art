# Maple gust preview

The tree is Fabian Riedel / Kaschte's `oa_tree_maple_1.blend`, from
`kaschte/trees/trees.zip` in the [Unknown Horizons graphics repository](https://github.com/unknown-horizons/gfx).
The local source is `external/uh-gfx/trees/oa_tree_maple_1.blend` with SHA-256
`0ff7a3189ddf661aa913cc4a9cd6a47d735ec9d0a708c7efce3d3d7e548b9697`.
The source model, adapted scene and derived images retain the project's
[CC BY-SA 3.0 license](https://creativecommons.org/licenses/by-sa/3.0/).

Run from the Unknown Horizons checkout:

```sh
external/blender-2.79b-linux-glibc219-x86_64/blender -b -noaudio -t 4 \
  --factory-startup --disable-autoexec --python-exit-code 1 \
  external/uh-gfx/trees/oa_tree_maple_1.blend \
  --python external/uh-gfx/maple-wind-review/render.py
.venv-container/bin/python external/uh-gfx/maple-wind-review/compare.py
```

The editable scene opens at 45°. The render script rotates the tree around its
trunk base for the other three headings. The 22 native RGBA frames per heading
use a 256×320 canvas at half scale and last 80 ms each. The preview GIF adds a
1.1-second pause in the still pose between gusts. Both ends of every sequence
match the installed mature HD idle exactly.
