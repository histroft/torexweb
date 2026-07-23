"""Single source of truth for scene textures exposed by WEB_NST."""

WALL_TEXTURES = (
    ("decor/wall.jpg", "Стена 1"),
    ("decor/wall2.jpg", "Стена 2"),
    ("decor/wall3.jpg", "Стена 3"),
    ("decor/wall5.jpg", "Стена 5"),
    ("decor/wall6.jpg", "Стена 6"),
    ("decor/wall7.png", "Стена 7"),
    ("decor/wall8.png", "Стена 8"),
    ("decor/wall9.png", "Стена 9"),
    ("decor/wall10.png", "Стена 10"),
    ("decor/wall11.jpg", "Стена 11"),
)

FLOOR_TEXTURES = (
    ("decor/floor.jpg", "Пол 1"),
    ("decor/floor.png", "Пол 2"),
    ("decor/floor2.png", "Пол 3"),
)

SCENE_ASSETS = frozenset(
    asset
    for asset, _label in (*WALL_TEXTURES, *FLOOR_TEXTURES)
)
