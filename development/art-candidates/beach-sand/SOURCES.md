# Beach sand terrain

The original Unknown Horizons `ts_beach0` sprites in `original-sd/` were added
by UnknownScribe (Daniel Stephens), in commit `b74661251`. They are preserved
here for reference and for the historical natural-grass preview.

`development/make_hd_sand.py` renders the four active native 2× sprites from a
seeded periodic sand material. The footprint comes from the full land tile
in `ts_habitat0`. The sand color follows the original terrain and the active
coastline palette. The original sprites and HD artwork are CC BY-SA 3.0.
The same generator exports the editor's 64×64 brush cursor from the 45° view.

Approved variant A uses the same native texture and camera-space phase in
full sand, grass transitions, and dry surf. The sand reference is the
original SD sprite series from this directory. The grass edge and animated
water remain their own layers. For source regeneration, use
`development/make_natural_grass.py --coast-only DESTINATION` together with
`development/make_water_d.py SOURCE DESTINATION --surf-only`.
