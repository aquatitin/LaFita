# Estructura de temes del temari.
# Substitueix els placeholders "Tema N" pels títols reals quan els tinguis.

TEMES_COMUNA = {
    1: "Tema 1",
    2: "Tema 2",
    3: "Tema 3",
    4: "Tema 4",
    5: "Tema 5",
    6: "Tema 6",
    7: "Tema 7",
    8: "Tema 8",
    9: "Tema 9",
    10: "Tema 10",
    11: "Tema 11",
    12: "Tema 12",
    13: "Tema 13",
    14: "Tema 14",
    15: "Tema 15",
    16: "Tema 16",
    17: "Tema 17",
    18: "Tema 18",
    19: "Tema 19",
    20: "Tema 20",
    21: "Tema 21",
    22: "Tema 22",
    23: "Tema 23",
    24: "Tema 24",
    25: "Tema 25",
    26: "Tema 26",
    27: "Tema 27",
    28: "Tema 28",
    29: "Tema 29",
    30: "Tema 30",
    31: "Tema 31",
    32: "Tema 32",
    33: "Tema 33",
    34: "Tema 34",
    35: "Tema 35",
}

TEMES_ESPECIFICA_GENERAL = {
    1: "Tema 1",
    2: "Tema 2",
    3: "Tema 3",
    4: "Tema 4",
    5: "Tema 5",
    6: "Tema 6",
    7: "Tema 7",
    8: "Tema 8",
    9: "Tema 9",
    10: "Tema 10",
    11: "Tema 11",
    12: "Tema 12",
    13: "Tema 13",
    14: "Tema 14",
    15: "Tema 15",
    16: "Tema 16",
    17: "Tema 17",
    18: "Tema 18",
    19: "Tema 19",
    20: "Tema 20",
    21: "Tema 21",
    22: "Tema 22",
    23: "Tema 23",
    24: "Tema 24",
    25: "Tema 25",
    26: "Tema 26",
    27: "Tema 27",
    28: "Tema 28",
    29: "Tema 29",
    30: "Tema 30",
}

PARTS = {
    "comuna": {
        "nom": "Part comuna",
        "temes": TEMES_COMUNA,
    },
    "especifica_general": {
        "nom": "Part específica (opció general)",
        "temes": TEMES_ESPECIFICA_GENERAL,
    },
    "examen_real": {
        "nom": "Examen real",
        "temes": {},  # els exàmens reals s'organitzen per any, no per tema
    },
}


def temes_de(part: str) -> dict:
    return PARTS.get(part, {}).get("temes", {})
