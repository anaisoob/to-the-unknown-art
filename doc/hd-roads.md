# HD road materials by population tier

Approved on 2026-11-28. Each active population tier has a distinct road material:

| Tier | Action set | Poly Haven material |
| --- | --- | --- |
| Sailors | `as_trail` | [Dirt](https://polyhaven.com/a/dirt) |
| Pioneers | `as_gravel_path` | [Gravel Floor](https://polyhaven.com/a/gravel_floor) |
| Settlers | `as_rough_stone_path` | [Cobblestone Floor 13](https://polyhaven.com/a/cobblestone_floor_13) |
| Citizens | `as_stone_path` | [Cobblestone Floor 08](https://polyhaven.com/a/cobblestone_floor_08) |
| Merchants | `as_flagstone_path` | [Stone Tiles 02](https://polyhaven.com/a/stone_tiles_02) |

All materials are CC0. See `doc/LICENSE` for source links. These are native
128x64 sprites displayed on the original logical 64x32 canvas. RGB detail comes
from 2K diffuse/normal textures, with fixed directional shading. Only the original
road alpha coverage masks are resampled, preserving existing widths, endpoints,
bends, junctions and filled squares. Road surface orientation remains in the
shared isometric screen grid so the loader's rotated action aliases do not
introduce material seams between neighbouring tiles. This is a material
replacement, not a reconstruction of the original road models.

The fifteen original canonical actions per set retain all four headings and
the loader's generated orientations. The existing player/settlement tier-upgrade
flow changes both existing and newly built roads. Costs, speed, health and
pathfinding remain unchanged. New Settlers and Merchants sets replace their
previous visual fallback to gravel and cobblestone respectively.
Loading an older save resolves each road's saved tier to the corresponding
current material, including roads saved with those older fallback sets.

## Reserved future Aristocrats avenue

`TIER.ARISTOCRATS` exists in the constants, but is above `TIER.CURRENT_MAX`
(`TIER.MERCHANTS`). Do not unlock that population tier as part of road artwork.
The approved future material is
[Patterned Paving 02](https://polyhaven.com/a/patterned_paving_02), CC0, with a
decorative stone border. Its source maps are retained in
`external/polyhaven/patterned_paving_02/`. When Aristocrats becomes playable,
create its own complete road action set and enable the tier mapping in
`content/objects/buildings/trail.yaml`. No Aristocrats road set is currently
registered or used in the game.

## Reproduction

Download the active materials (plus the reserved material) using
`development/get_polyhaven.py --texture`. Original SD coverage inputs and their
hashes are retained in `external/uh-gfx/hd-roads/original-sd/` and
`original-layout.json` in the same folder. Run:

```sh
.venv-container/bin/python -m development.make_hd_roads
.venv-container/bin/python -m development.install_hd_roads
```

The generator stages its output in `external/uh-gfx/hd-roads/native/` and the
installer validates all materials, frame hashes and alpha coverage before
copying the complete sets to the game. It preserves the SD backups externally.
