# SPDX-License-Identifier: GPL-2.0-or-later
"""HD tree source and review labels keyed by the active action-set IDs."""

LABELS = {
    "as_maple0": ("javor", "Javor"),
    "as_birch0": ("breza", "Breza"),
    "as_spruce0": ("smreka", "Smreka"),
    "as_maple1": ("javor-1", "Javor 1"),
    "as_maple2": ("javor-2", "Javor 2"),
    "as_maple3": ("javor-3", "Javor 3"),
    "as_spruce1": ("smreka-1", "Smreka 1"),
    "as_tupelo0": ("bukva", "Bukva"),
    "as_tupelo1": ("divlji-kesten", "Divlji kesten"),
    "as_tupelo2": ("secerasti-javor", "Šećerni javor"),
    "as_alder_tevy_hd": ("siva-joha", "Siva joha"),
    "as_fir_ph_a_hd": ("jela", "Jela"),
    "as_fir_ph_b_fuller_hd": ("gusta-jela", "Jela s gustom krošnjom"),
    "as_pine_ph_a_hd": ("bor", "Bor"),
    "as_broadleaf_ph1_hd": ("otocno-drvo", "Otočno drvo"),
}
POSES = (1, 4, 7, 10, 13, 16, 19)

# Legacy models open directly in Blender Internal, just like maple 0.
LEGACY = {
    "as_maple1": "oa_tree_maple_2.blend",
    "as_maple2": "oa_tree_maple_3.blend",
    "as_maple3": "oa_tree_maple_1.blend",
    "as_spruce1": "oa_tree_spruce_2.blend",
}

# The heights and model variants correspond to the installed mature HD frames.
TEVY = {
    "as_tupelo0": ("european-beech", .105),
    "as_tupelo1": ("horse-chestnut", .103),
    "as_tupelo2": ("sugar-maple", .12),
    "as_alder_tevy_hd": ("grey-alder", .126),
}
TEVY_SUPERSAMPLE_4 = {
    "as_tupelo0": (315,),
    "as_tupelo1": (225, 315),
    "as_tupelo2": (315,),
    "as_alder_tevy_hd": (315,),
}

POLY_HAVEN = {
    "as_fir_ph_a_hd": ("fir_tree_01/fir_tree_01_a_LOD0", 11, .073),
    "as_fir_ph_b_fuller_hd": ("fir_tree_01/fir_tree_01_b_LOD0", 11, .073),
    "as_pine_ph_a_hd": ("pine_tree_01/pine_tree_01_a_LOD0", 11, .075),
    "as_broadleaf_ph1_hd": ("island_tree_02/island_tree_02_LOD0", 5.6, .124),
}
