"""Normalització de text i detecció de preguntes duplicades."""

import re
import unicodedata
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from math import ceil

LLINDAR_PER_DEFECTE = 0.85
# Prefiltre barat (Jaccard de tokens) abans de calcular el ratio de difflib,
# per poder escanejar milers de preguntes en temps raonable.
LLINDAR_PREFILTRE = 0.5


def normalitza(text: str) -> str:
    """Minúscules, sense accents, sense puntuació, espais col·lapsats."""
    if not text:
        return ""
    text = text.lower()
    text = unicodedata.normalize("NFD", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def similitud_normalitzada(norm_a: str, norm_b: str) -> float:
    """Ratio de difflib entre dos textos ja normalitzats (0..1)."""
    if not norm_a or not norm_b:
        return 0.0
    return SequenceMatcher(None, norm_a, norm_b).ratio()


def _jaccard(tokens_a: set, tokens_b: set) -> float:
    if not tokens_a or not tokens_b:
        return 0.0
    interseccio = len(tokens_a & tokens_b)
    unio = len(tokens_a | tokens_b)
    return interseccio / unio


def busca_similars(enunciat: str, candidats: list, llindar: float = LLINDAR_PER_DEFECTE,
                   maxim: int = 5) -> list:
    """Compara un enunciat amb una llista de candidats.

    `candidats` és una llista de tuples (id, enunciat_original).
    Retorna [{id, enunciat, similitud}] ordenat per similitud descendent.
    """
    norm = normalitza(enunciat)
    if not norm:
        return []
    tokens = set(norm.split())

    resultats = []
    comparador = SequenceMatcher()
    comparador.set_seq2(norm)
    for cid, cenunciat in candidats:
        cnorm = normalitza(cenunciat)
        if _jaccard(tokens, set(cnorm.split())) < LLINDAR_PREFILTRE:
            continue
        comparador.set_seq1(cnorm)
        if comparador.real_quick_ratio() < llindar or comparador.quick_ratio() < llindar:
            continue
        s = comparador.ratio()
        if s >= llindar:
            resultats.append({"id": cid, "enunciat": cenunciat, "similitud": round(s, 3)})

    resultats.sort(key=lambda r: r["similitud"], reverse=True)
    return resultats[:maxim]


def escaneja_parells(preguntes: list, llindar: float = LLINDAR_PER_DEFECTE) -> list:
    """Escaneja tota la base i retorna parells sospitosos de duplicat.

    `preguntes` és una llista de tuples (id, enunciat).
    Retorna [{id_a, enunciat_a, id_b, enunciat_b, similitud}].
    """
    normalitzades = [
        (pid, enunciat, normalitza(enunciat)) for pid, enunciat in preguntes
    ]
    docs = [(pid, e, n, set(n.split())) for pid, e, n in normalitzades if n]

    # Filtre de prefix: dos textos amb Jaccard >= llindar de prefiltre han de
    # compartir com a mínim un token del seu "prefix" (els tokens més rars).
    # Així només comparem parells candidats, no tots els O(n²) parells.
    frequencia = Counter()
    for _, _, _, tokens in docs:
        frequencia.update(tokens)

    index = defaultdict(list)
    for posicio, (_, _, _, tokens) in enumerate(docs):
        ordenats = sorted(tokens, key=lambda t: (frequencia[t], t))
        mida_prefix = len(ordenats) - ceil(LLINDAR_PREFILTRE * len(ordenats)) + 1
        for token in ordenats[:mida_prefix]:
            index[token].append(posicio)

    candidats_vistos = set()
    parells = []
    comparador = SequenceMatcher()
    for posicions in index.values():
        for a in range(len(posicions)):
            i = posicions[a]
            for b in range(a + 1, len(posicions)):
                j = posicions[b]
                clau = (i, j) if i < j else (j, i)
                if clau in candidats_vistos:
                    continue
                candidats_vistos.add(clau)

                id_a, enun_a, norm_a, tok_a = docs[clau[0]]
                id_b, enun_b, norm_b, tok_b = docs[clau[1]]
                if _jaccard(tok_a, tok_b) < LLINDAR_PREFILTRE:
                    continue
                comparador.set_seq2(norm_a)
                comparador.set_seq1(norm_b)
                # cascada de filtres barats abans del ratio() car
                if comparador.real_quick_ratio() < llindar:
                    continue
                if comparador.quick_ratio() < llindar:
                    continue
                s = comparador.ratio()
                if s >= llindar:
                    parells.append({
                        "id_a": id_a,
                        "enunciat_a": enun_a,
                        "id_b": id_b,
                        "enunciat_b": enun_b,
                        "similitud": round(s, 3),
                    })

    parells.sort(key=lambda p: p["similitud"], reverse=True)
    return parells
