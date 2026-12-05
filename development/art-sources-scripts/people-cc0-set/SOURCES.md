# HD people prototype cast

The cast covers all sixteen SD human sprite sets referenced by the unit YAML
definitions on `hd-buildings`. The eleven resident designs follow the current
Sailors' five variants and the male/female Pioneer, Settler and Citizen pairs.
The five worker designs are carrier, farmer, herder, hunter and lumberjack.

The underlying animated rigs are by Quaternius and are distributed under CC0:

- [Farmer](https://poly.pizza/m/7pn3R6hPvE)
- [Animated Woman](https://poly.pizza/m/qJ2gsTUBHL)
- [Hooded Adventurer](https://poly.pizza/m/y9KWOVG21R)
- [King](https://poly.pizza/m/I1gTjmuK2m)
- [Worker](https://poly.pizza/m/Yg2bQZO6Hj)

The full URLs, download hashes and animation/material metadata are stored in
`models.json`. The downloaded Man model was looked at during selection and
does not contribute to any of these designs. Blender costumes, mesh
modifications and props are built by `cast.py` and `render.py`. These reuse the
render environment of the reviewed farmer prototype next to this directory.
All clothing and tool positions are original adaptations. The game sprites
were used for visual comparison and the established canvas, action and heading
keys.

After rendering, the editable rigged scenes are in `scenes/`. They include the
donor animations, clothes and props. The eight-view previews contain the same
action keys as the current SD sets, with 1 sample for idle poses and 16 for
motion clips. Their GIFs use a common review pace so the differences in the
poses can be compared easily. Runtime timing and mapping remain a separate
integration decision if these designs are approved.

From the game repository root:

    external/blender-4.5.16-linux-x64/blender -b -t 4 --factory-startup --disable-autoexec --python-exit-code 1 --python external/uh-gfx/people-cc0-set/render.py -- --samples 36
    .venv-container/bin/python external/uh-gfx/people-cc0-set/compare.py

The reviewed hunter and lumberjack renders use 28 samples after their framing
adjustment; rerender those two with `--samples 28 as_hunterunit0 as_lumberjackunit0`
to match the reviewed setup.

## Women's garment clearance

The four skirts now follow the pelvis, with profiles fitted around the full
walk cycle. Mornarka II's bodice ends above the trousers. The source rig's
original gait is used in each corrected preview. The previous five scenes
are retained in `skirt-before/`.

`skirt_check.py` checks the evaluated garment mesh against both the legs and
shoes every quarter frame during the idle and walk loops. All five corrected
scenes passed 452 sampled poses each. The same check detected the reported
intersections in the previous garments.

Regenerate the five corrected designs from the repository root:

    external/blender-4.5.16-linux-x64/blender -b -t 4 --factory-startup --disable-autoexec --python-exit-code 1 --python external/uh-gfx/people-cc0-set/render.py -- --samples 36 as_female as_female2 as_pioneerfemale0 as_settlerfemale0 as_citizenfemale0
    .venv-container/bin/python external/uh-gfx/people-cc0-set/compare.py --group residents

## Motion-following dress revision

The rigid wide-skirt preview was rejected. The revised narrow profiles keep
the hem skinned to the hips and the thighs, with the mesh parented to the rig
so it follows the character's turn. The four skirted designs have a shorter
stride and use the visible portion of the skin-weighted donor stockings.
Mornarka II keeps her revised short bodice. The rejected rigid draft is
archived in `skirt-v2/`.
