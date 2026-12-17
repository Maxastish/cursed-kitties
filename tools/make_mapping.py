"""Generate mapping.json: which mod image goes to which game texture and where."""
import json
CARD_RECTS = [
    ("00_fool", "The Fool", (333, 1646, 666, 343), 90),
    ("02_high_priestess", "The High Priestess", (39, 791, 343, 666), 0),
    ("09_hermit", "The Hermit", (469, 62, 348, 667), 0),
    ("10_wheel_of_fortune", "Wheel of Fortune", (435, 790, 667, 343), 90),
    ("12_hanged_man", "The Hanged Man", (1550, 790, 347, 668), 180),
    ("13_death", "Death", (75, 72, 343, 667), 180),
    ("15_devil", "The Devil", (1661, 67, 344, 667), 0),
    ("16_tower", "The Tower", (867, 70, 344, 667), 180),
    ("18_moon", "The Moon", (1265, 67, 343, 668), 0),
    ("19_sun", "The Sun", (1152, 789, 347, 667), 0),
]
BACK = {"image": "tarot/back/{season}/{style}.jpg", "rect": [1064, 1590, 812, 442], "rotate": 90, "fit": "cover"}

def tarot_ops(dud):
    ops = []
    for name, _, rect, rot in CARD_RECTS:
        if dud and name == "12_hanged_man":
            ops.append({"op": "place", "image": BACK["image"], "rect": [1527, 763, 389, 715], "rotate": 180, "fit": "cover", "mode": "replace"})
            continue
        ops.append({"op": "place", "image": f"tarot/{{tarot_set}}/{{style}}/{name}.jpg", "rect": list(rect), "rotate": rot, "fit": "stretch", "mode": "replace"})
    ops.append({"op": "place", **BACK, "mode": "replace"})
    return ops

FACE = [190, 200, 1740, 1170]
PLANCH_BBOX = [663, 1369, 929, 420]
slots = [
    {"id": "tarot", "title": "Карты Таро", "group": "tarot", "file": "sharedassets2.assets",
     "texture": "Tarot cards_Tarot Cards_AlbedoTransparency", "size": [2048, 2048], "ops": tarot_ops(False)},
    {"id": "tarot_dud", "title": "Карты Таро (запасной набор)", "group": "tarot", "file": "sharedassets2.assets",
     "texture": "Tarot cards_Tarot Cards dud_AlbedoTransparency", "size": [2048, 2048], "ops": tarot_ops(True)},
    {"id": "tarot_normal", "title": "Карты Таро, рельеф", "group": "tarot", "file": "sharedassets2.assets",
     "texture": "Tarot cards_Tarot Cards_Normal", "size": [2048, 2048], "ops": [{"op": "fill", "color": "median"}]},
    {"id": "ouija", "title": "Доска Уиджи и планшетка", "group": "ouija", "file": "sharedassets2.assets",
     "texture": "Ouija Board_Ouija Board_AlbedoTransparency", "size": [2048, 2048], "keep_alpha": True, "ops": [
        {"op": "place", "image": "ouija/{season}/{items_style}/face.jpg", "rect": FACE, "fit": "stretch", "mode": "replace"},
        {"op": "place", "image": "ouija/{season}/{items_style}/planchette.png", "rect": [600, 1340, 1050, 500], "fit": "stretch"}]},
    {"id": "ouija_normal", "title": "Доска Уиджи, рельеф", "group": "ouija", "file": "sharedassets2.assets",
     "texture": "Ouija Board_Ouija Board_Normal", "size": [2048, 2048], "ops": [{"op": "fill", "color": "median", "rects": [FACE, PLANCH_BBOX]}]},
    {"id": "ouija_broken", "title": "Сломанная доска Уиджи", "group": "ouija", "file": "sharedassets4.assets",
     "texture": "Broken Ouija_Ouija Board Broken_AlbedoTransparency", "size": [2048, 2048], "keep_alpha": True, "ops": [
        {"op": "place", "image": "ouija/{season}/{items_style}/face.jpg", "rect": FACE, "fit": "stretch", "mode": "replace"}]},
    {"id": "ouija_broken_normal", "title": "Сломанная доска Уиджи, рельеф", "group": "ouija", "file": "sharedassets4.assets",
     "texture": "Broken Ouija_Ouija Board Broken_Normal", "size": [2048, 2048], "ops": [{"op": "fill", "color": "median", "rects": [FACE]}]},
    {"id": "summon", "title": "Круг призыва", "group": "summon", "file": "sharedassets4.assets",
     "texture": "Summon Circle_Summon circle_AlbedoTransparency", "size": [2048, 2048], "ops": [
        {"op": "fill", "color": [0, 0, 0, 0]},
        {"op": "place", "image": "summon/{season}/{items_style}.png", "fit": "contain", "mode": "replace"}]},
    {"id": "summon_normal", "title": "Круг призыва, рельеф", "group": "summon", "file": "sharedassets4.assets",
     "texture": "Summon Circle_Summon circle_Normal", "size": [2048, 2048], "ops": [{"op": "fill", "color": "median"}]},
]
ITEMS = [("mirror", "Проклятое зеркало", "Mirror_Mirror_AlbedoTransparency", [(1, 1.0), (2, 0.5)]),
         ("voodoo", "Кукла вуду", "Tortured Voodoo Doll_Tortured Voodoo Doll_AlbedoTransparency", [(1, 1.0)]),
         ("paw", "Обезьянья лапа", "Monkeys paw_Monkeys paw_AlbedoTransparency", [(1, 0.9)]),
         ("music", "Музыкальная шкатулка", "Music Box_Music Box_AlbedoTransparency", [(1, 1.1), (2, 0.6)])]
for key, title, tex, fields in ITEMS:
    ops = [{"op": "recolor", "field": f"items3d/{key}/{{items_style}}_field{i}.png", "detail": k} for i, k in fields]
    ops.append({"op": "place", "image": f"items3d/{key}/{{season}}/{{items_style}}_overlay.png", "fit": "stretch"})
    slots.append({"id": key, "title": title, "group": "items3d", "file": "sharedassets2.assets", "texture": tex,
                  "size": [2048, 2048], "keep_alpha": True, "ops": ops})

slots.append({"id": "mirror_crack", "title": "Трещины на зеркале", "group": "items3d", "file": "globalgamemanagers.assets",
              "texture": "Mirror_Mirror Glass Crack_Emission", "size": [2048, 2048],
              "ops": [{"op": "place", "image": "items3d/mirror/{season}/{items_style}_crack.png", "fit": "stretch", "mode": "replace"}]})

def item_of(slot_id):
    for key in ("tarot", "ouija", "summon", "mirror", "voodoo", "paw", "music"):
        if slot_id.startswith(key):
            return key
    raise ValueError(slot_id)

for slot in slots:
    key = item_of(slot["id"])
    for op in slot["ops"]:
        for f in ("image", "field"):
            if f in op:
                op[f] = op[f].replace("{style}", "{style_%s}" % key).replace("{items_style}", "{style_%s}" % key)

data = {"_help": [
    "Привязка картинок мода к текстурам игры. Значения подобраны по сканированию текстур версии игры на декабрь 2026 года.",
    "rect: [x, y, ширина, высота] в пикселях от левого верхнего угла текстуры.",
    "rotate: поворот картинки по часовой стрелке в градусах.",
    "Плейсхолдеры: {tarot_set} = classic, costume или newyear; {style_<предмет>} = A, B, C или D (предметы: tarot, ouija, summon, mirror, voodoo, paw, music); {season} = regular или newyear."],
    "slots": slots}
from pathlib import Path
json.dump(data, open(Path(__file__).resolve().parent.parent / "mapping.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(len(slots))
