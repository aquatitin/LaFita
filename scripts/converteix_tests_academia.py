"""Converteix els JSON de l'eina de tests de l'acadèmia al format d'importació.

Format d'entrada: fitxers amb {"questions": [...]} on cada pregunta té
"text", "answers" (amb "key" i "isCorrectOption"), "topicId", "topicReason",
"testName", etc.

Ús:
    python scripts/converteix_tests_academia.py sortida.json entrada1.json [entrada2.json ...]

El resultat és una llista de preguntes a punt per importar des de la pantalla
«Importa / Exporta» de l'app (part específica opció general, origen «academia»).
"""

import json
import re
import sys
import unicodedata
from pathlib import Path


def neteja_text(text: str) -> str:
    """Treu artefactes d'extracció ("Q uantitativament") i espais sobrants."""
    text = (text or "").strip()
    text = re.sub(r"^([A-ZÀ-Ý]) (?=[a-zà-ÿ])", r"\1", text)
    text = re.sub(r"\s+", " ", text)
    return text


def _normalitza(text: str) -> str:
    text = text.lower().strip()
    text = unicodedata.normalize("NFD", text)
    return "".join(c for c in text if unicodedata.category(c) != "Mn")


def lletra_correcta(pregunta: dict) -> str:
    """Troba la lletra correcta: primer per isCorrectOption, si no pel text."""
    for resposta in pregunta.get("answers", []):
        if resposta.get("isCorrectOption"):
            return resposta["key"].upper()

    text_correcte = _normalitza(pregunta.get("correctAnswer") or "")
    if text_correcte:
        for resposta in pregunta.get("answers", []):
            if _normalitza(resposta.get("text") or "") == text_correcte:
                return resposta["key"].upper()
    return ""


def converteix_pregunta(pregunta: dict) -> dict:
    opcions = {r["key"].lower(): neteja_text(r.get("text") or "")
               for r in pregunta.get("answers", [])}
    explicacio = neteja_text(pregunta.get("topicReason") or "")
    if not explicacio:
        explicacio = f"Pregunta importada del test de l'acadèmia ({pregunta.get('testName', 'desconegut')})."

    return {
        "part": "especifica_general",
        "tema": pregunta.get("topicId"),
        "enunciat": neteja_text(pregunta.get("text") or ""),
        "opcio_a": opcions.get("a", ""),
        "opcio_b": opcions.get("b", ""),
        "opcio_c": opcions.get("c", ""),
        "opcio_d": opcions.get("d", ""),
        "correcta": lletra_correcta(pregunta),
        "explicacio": explicacio,
        "dificultat": "normal",
        "origen": "academia",
        "font": pregunta.get("testName") or "Test acadèmia",
        "revisada": False,
        "activa": True,
    }


def main() -> None:
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)

    sorti = Path(sys.argv[1])
    convertides = []
    for ruta in sys.argv[2:]:
        dades = json.loads(Path(ruta).read_text(encoding="utf-8"))
        preguntes = dades.get("questions", dades if isinstance(dades, list) else [])
        for pregunta in preguntes:
            convertides.append(converteix_pregunta(pregunta))
        print(f"{ruta}: {len(preguntes)} preguntes")

    sorti.write_text(json.dumps(convertides, ensure_ascii=False, indent=2),
                     encoding="utf-8")
    print(f"\nTotal: {len(convertides)} preguntes escrites a {sorti}")


if __name__ == "__main__":
    main()
