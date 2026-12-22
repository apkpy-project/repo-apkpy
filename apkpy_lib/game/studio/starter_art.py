"""Small pictures the ready behaviours bring when the game has none for them: a hero, a slime, a bat, a turret,
a coin, a heart (full and empty), a key, a door, spikes, a flag, a star, bullets and a character to talk to.

Each is drawn here from a grid of letters (one letter, one pixel), so the package carries no picture files and
every game gets the same ones. They are written once into the game's assets/ and never over a file that is there.
"""
import os

PALETTE = {
    "K": (27, 27, 42), "W": (255, 255, 255), "E": (20, 20, 30), "R": (224, 74, 74), "r": (160, 40, 52),
    "S": (244, 195, 154), "B": (59, 111, 216), "b": (36, 70, 150), "Y": (255, 210, 63), "y": (214, 150, 30),
    "O": (240, 140, 42), "G": (76, 175, 80), "g": (46, 125, 50), "P": (142, 92, 217), "p": (96, 56, 160),
    "L": (255, 243, 176), "M": (154, 160, 166), "N": (95, 99, 104), "C": (141, 90, 43), "c": (100, 62, 30),
    "T": (196, 138, 74), "Q": (110, 200, 230),
}

ART = {
    "hero": ([
        "......KKKK......",
        ".....KRRRRK.....",
        "....KRRRRRRK....",
        "...KKKKKKKKKK...",
        "....KSSSSSSK....",
        "....KSESSESK....",
        "....KSSSSSSK....",
        ".....KSSSSK.....",
        "....KBBBBBBK....",
        "...KSBBBBBBSK...",
        "...KSBBBBBBSK...",
        "....KBBBBBBK....",
        "....KbbKKbbK....",
        "....KbbK.KbbK...",
        "....KKKK.KKKK...",
        "................",
    ], 1),
    "slime": ([
        "................",
        "................",
        "................",
        "................",
        "................",
        "......KKKK......",
        "....KKPPPPKK....",
        "...KPPPPPPPPK...",
        "..KPPWWPPWWPPK..",
        "..KPPWEPPWEPPK..",
        ".KPPPPPPPPPPPPK.",
        ".KPPPPPPPPPPPPK.",
        ".KPPPPPPPPPPPPK.",
        ".KppppppppppppK.",
        "..KKKKKKKKKKKK..",
        "................",
    ], 1),
    "bat": ([
        "................",
        "................",
        "................",
        "K..............K",
        "KK....K..K....KK",
        "KNK...KKKK...KNK",
        "KNNK.KNNNNK.KNNK",
        "KNNNKNRNNRNKNNNK",
        "KNNNNNNNNNNNNNNK",
        ".KNNKNNNNNNKNNK.",
        "..KK.KNWWNK.KK..",
        "......KNNK......",
        ".......KK.......",
        "................",
        "................",
        "................",
    ], 1),
    "turret": ([
        "................",
        "................",
        "......KKKK......",
        ".....KMMMMK.....",
        "....KMMMMMMK....",
        "...KMMRRRRMMK...",
        "...KMMRYYRMMK...",
        "...KMMRRRRMMK...",
        "...KMMMMMMMMK...",
        "..KKKKKKKKKKKK..",
        "..KNNNNNNNNNNK..",
        "..KNNMNNNNMNNK..",
        "..KNNNNNNNNNNK..",
        "..KNNNNNNNNNNK..",
        "..KKKKKKKKKKKK..",
        "................",
    ], 1),
    "friend": ([
        "................",
        ".....KKKKKK.....",
        "....KCCCCCCK....",
        "...KCCCCCCCCK...",
        "...KCSSSSSSCK...",
        "...KCSESSESCK...",
        "...KCSSSSSSCK...",
        "....KSSRRSSK....",
        ".....KSSSSK.....",
        "....KGGGGGGK....",
        "...KSGGGGGGSK...",
        "...KSGGGGGGSK...",
        "....KGGGGGGK....",
        "....KggKKggK....",
        "....KKKK.KKKK...",
        "................",
    ], 1),
    "coin": ([
        "...KKKKKK...",
        "..KYYYYYYK..",
        ".KYYLLYYYyK.",
        "KYYLYYYYYYyK",
        "KYLYYyyYYYyK",
        "KYYYYyYYYYyK",
        "KYYYYyYYYYyK",
        "KYYYYyyYYYyK",
        "KYYYYYYYYyyK",
        ".KYYYYYYyyK.",
        "..KyyyyyyK..",
        "...KKKKKK...",
    ], 1),
    "heart": ([
        ".KK.KK...KK.KK..",
        "KRRKRRK.KNNKNNK.",
        "KRWRRRK.KNNNNNK.",
        "KRRRRRK.KNNNNNK.",
        ".KRRRK...KNNNK..",
        "..KRK.....KNK...",
        "...K.......K....",
        "................",
    ], 2),
    "key": ([
        "............",
        "..KKKK......",
        ".KYYYYK.....",
        "KYYKKYYK....",
        "KYK..KYKKKKK",
        "KYYKKYYYYYYK",
        ".KYYYYKKYKYK",
        "..KKKK.KKKKK",
        "............",
        "............",
        "............",
        "............",
    ], 1),
    "door": ([
        "KKKKKKKKKKKKKKKK",
        "KccccccccccccccK",
        "KcCCCCCCCCCCCCcK",
        "KcCTCCCCCCCCTCcK",
        "KcCCCCCCCCCCCCcK",
        "KcCCCCCCCCCCCCcK",
        "KcCCCCCCCCCCCCcK",
        "KcCTCCCCCCCCTCcK",
        "KcCCCCCCCCCCCCcK",
        "KcCCCCCCCCCKKCcK",
        "KcCCCCCCCCKYYKcK",
        "KcCCCCCCCCKYYKcK",
        "KcCCCCCCCCCKKCcK",
        "KcCTCCCCCCCCTCcK",
        "KcCCCCCCCCCCCCcK",
        "KcCCCCCCCCCCCCcK",
        "KcCCCCCCCCCCCCcK",
        "KcCTCCCCCCCCTCcK",
        "KcCCCCCCCCCCCCcK",
        "KcCCCCCCCCCCCCcK",
        "KcCCCCCCCCCCCCcK",
        "KccccccccccccccK",
        "KKKKKKKKKKKKKKKK",
        "................",
    ], 1),
    "spikes": ([
        "...K.......K....",
        "..KWK.....KWK...",
        "..KMK.....KMK...",
        ".KMWMK...KMWMK..",
        ".KMMMK...KMMMK..",
        "KMMWMMK.KMMWMMK.",
        "KNNNNNNKNNNNNNNK",
        "KKKKKKKKKKKKKKKK",
    ], 1),
    "flag": ([
        "KK..........",
        "KWKKKKK.....",
        "KWKGGGGKK...",
        "KWKGGGGGGKK.",
        "KWKGGLGGGGGK",
        "KWKGGGGGGKK.",
        "KWKgggggKK..",
        "KWKKKKKK....",
        "KWK.........",
        "KWK.........",
        "KWK.........",
        "KWK.........",
        "KWK.........",
        "KWK.........",
        "KWK.........",
        "KWK.........",
        "KWK.........",
        "KMK.........",
        "KNNK........",
        "KKKK........",
    ], 1),
    "star": ([
        ".......KK.......",
        "......KYYK......",
        "......KYYK......",
        ".....KYYYYK.....",
        "KKKKKKYLYYKKKKKK",
        "KYYYYYYLYYYYYYYK",
        ".KYYYYYYYYYYYYK.",
        "..KYYYYYYYYYyK..",
        "...KYYYYYYYyK...",
        "...KYYYYYYYyK...",
        "..KYYYYKKYYYyK..",
        "..KYYYK..KYYyK..",
        ".KYYYK....KYyyK.",
        ".KYYK......KyyK.",
        "KYKK........KKyK",
        "KK............KK",
    ], 1),
    "bullet": ([
        ".KKKK.",
        "KLYYOK",
        "KYYYOK",
        "KYYOOK",
        "KOOOOK",
        ".KKKK.",
    ], 1),
    "enemy_bullet": ([
        ".KKKK.",
        "KWRRrK",
        "KRRRrK",
        "KRRrrK",
        "KrrrrK",
        ".KKKK.",
    ], 1),
}


def frame_size(key):
    rows, frames = ART[key]
    return len(rows[0]) // frames, len(rows)


def image(key):
    """The picture as a PIL image (all its frames side by side)."""
    from PIL import Image
    rows, _ = ART[key]
    width = len(rows[0])
    img = Image.new("RGBA", (width, len(rows)), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        if len(row) != width:
            raise ValueError("%s: row %d is %d wide, not %d" % (key, y, len(row), width))
        for x, ch in enumerate(row):
            if ch != ".":
                img.putpixel((x, y), PALETTE[ch] + (255,))
    return img


def write(root, key):
    """assets/<key>.png in the game (kept as it is when it is there already); its path from the root."""
    rel = "assets/%s.png" % key
    path = os.path.join(root, *rel.split("/"))
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        image(key).save(path)
    return rel
