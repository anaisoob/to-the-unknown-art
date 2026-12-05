"""Appearance and action specifications for the HD character previews."""

# Linear RGB colors for clothing. Each role shares the lighting and framing of
# the approved farmer. Outfit labels select geometric pieces in render.py.
LINEN = (.40, .32, .23)
OAK = (.155, .088, .042)
COAL = (.045, .045, .035)
BLUE = (.065, .105, .17)
OLIVE = (.14, .17, .095)
RUST = (.24, .085, .055)
WINE = (.16, .045, .056)
MOSS = (.095, .137, .086)
GOLD = (.39, .24, .086)
SLATE = (.089, .106, .134)
CREAM = (.48, .41, .30)

# ID, Croatian review label, donor, upper garment, lower garment, accessories.
CAST = (
    ("as_male", "Mornar I", "farmer", LINEN, OAK, ("vest",)),
    ("as_female", "Mornarka I", "woman", BLUE, BLUE, ("skirt", "apron", "cap")),
    ("as_male2", "Mornar II", "worker", LINEN, OAK, ("vest", "cap")),
    ("as_female2", "Mornarka II", "woman", OLIVE, OAK, ("vest", "cap")),
    ("as_male3", "Mornar III", "farmer", OLIVE, MOSS, ("collar", "vest")),
    ("as_pioneermale0", "Pionir", "worker", RUST, OLIVE, ("felt", "collar", "vest")),
    ("as_pioneerfemale0", "Pionirka", "woman", RUST, OLIVE, ("skirt", "apron", "cap", "collar")),
    ("as_settlermale0", "Naseljenik", "worker", COAL, COAL, ("tall_hat", "collar", "coat")),
    ("as_settlerfemale0", "Naseljenica", "woman", BLUE, SLATE, ("skirt", "collar", "felt")),
    ("as_citizenmale0", "Građanin", "king", RUST, MOSS, ("tricorn", "collar", "coat")),
    ("as_citizenfemale0", "Građanka", "woman", BLUE, (.17, .17, .275), ("skirt", "collar", "tricorn", "lace")),
    ("as_carrier0", "Nosač", "farmer", LINEN, OLIVE, ("sack",)),
    ("as_farmer0", "Ratar", "farmer", (.26, .199, .125), (.118, .145, .099), ("basket",)),
    ("as_herder0", "Pastir", "worker", OLIVE, OAK, ("cap", "crook")),
    ("as_hunterunit0", "Lovac", "hood", MOSS, OAK, ("bow", "game")),
    ("as_lumberjackunit0", "Drvosječa", "farmer", RUST, MOSS, ("axe", "bundle")),
)

BODY_ACTIONS = {"idle": ("Idle", 1), "move": ("Walk", 16)}
SPECIALS = {
    "as_carrier0": {"idle_full": ("Idle", 1), "move_full": ("Walk", 16)},
    "as_hunterunit0": {
        "idle_full": ("Idle", 1), "idle_full_rabbit": ("Idle", 1),
        "move_full": ("Walk", 16), "move_full_rabbit": ("Walk", 16),
        "work": ("Interact", 16),
    },
    "as_lumberjackunit0": {
        "idle_full": ("Idle", 1), "move_full": ("Walk", 16), "work": ("Sword_Slash", 16),
    },
}
