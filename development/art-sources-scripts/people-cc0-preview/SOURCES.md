# CC0 farmer sprite prototype

- **Farmer** by Quaternius, public-domain dedication CC0 1.0.
  [Model and licence on Poly Pizza](https://poly.pizza/m/7pn3R6hPvE).
  [Original downloadable GLB](https://static.poly.pizza/81f2f0cf-6f53-4b57-92ea-dba0928620f2.glb).
- SHA-256 of `quaternius-farmer.glb`:
  `f7ae6e2596c6521d296fa5948783f1dac717807456ce5355e48719e81d15e9a6`.
- The prototype uses the author's included Walk animation on the stock rig.
  It adjusts the clothing palette and lighting, softens surface shading, and
  renders directly into 64×84 RGBA canvases with a 30° orthographic camera.
  The original game's 32×42 farmer sprites provide the scale and visual
  comparison. They are never used as texture or model inputs.
- Sixteen unique frames for each of the eight directions, 128 frames total.
  The preview GIF shows the original four-frame stride at approximately its
  original rate, and the 16-frame 3D walk at approximately its source speed.
  The default 32×42 logical-size row is the HD preview reduced to 1×.
- The prototype is local to this review. The rigged editable Blender scene
  is `ratar-hd-prototip.blend`.

From the repository root:

    external/blender-4.5.16-linux-x64/blender -b -t 4 --factory-startup --disable-autoexec --python-exit-code 1 --python external/uh-gfx/people-cc0-preview/render_farmer.py
    .venv-container/bin/python external/uh-gfx/people-cc0-preview/compare.py
