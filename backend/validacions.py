"""Validacions de preguntes i generació automàtica d'identificadors."""

from typing import Optional

from sqlmodel import Session, select

from .models import Pregunta
from .temes import temes_de

PARTS_VALIDES = ("comuna", "especifica_general", "examen_real")
DIFICULTATS_VALIDES = ("facil", "normal")
ORIGENS_VALIDS = ("propi", "academia")


def valida_pregunta(dades: dict) -> list:
    """Retorna una llista de missatges d'error (buida si tot és correcte)."""
    errors = []

    part = dades.get("part")
    if part not in PARTS_VALIDES:
        errors.append("La part ha de ser 'comuna', 'especifica_general' o 'examen_real'.")

    if not (dades.get("enunciat") or "").strip():
        errors.append("L'enunciat no pot ser buit.")
    if not (dades.get("explicacio") or "").strip():
        errors.append("L'explicació no pot ser buida.")

    for lletra in ("a", "b", "c", "d"):
        if not (dades.get(f"opcio_{lletra}") or "").strip():
            errors.append(f"L'opció {lletra.upper()} no pot ser buida.")

    correcta = (dades.get("correcta") or "").strip().upper()
    if correcta not in ("A", "B", "C", "D"):
        errors.append("Cal marcar exactament una resposta correcta (A, B, C o D).")

    dificultat = dades.get("dificultat")
    if dificultat not in DIFICULTATS_VALIDES:
        errors.append("La dificultat ha de ser 'facil' o 'normal'.")

    origen = dades.get("origen")
    if origen not in (None, "") and origen not in ORIGENS_VALIDS:
        errors.append("L'origen ha de ser 'propi' o 'academia'.")

    if part in ("comuna", "especifica_general"):
        tema = dades.get("tema")
        temes_valids = temes_de(part)
        if not isinstance(tema, int) or tema not in temes_valids:
            if temes_valids:
                errors.append(
                    f"El tema ha de ser un número entre 1 i {max(temes_valids)} per a aquesta part."
                )
            else:
                errors.append("Tema no vàlid per a aquesta part.")
    elif part == "examen_real":
        any_examen = dades.get("any")
        if not isinstance(any_examen, int) or not (1990 <= any_examen <= 2100):
            errors.append("Per a un examen real cal indicar l'any (ex. 2022).")

    return errors


def genera_id(session: Session, part: str, tema: Optional[int] = None,
              any_examen: Optional[int] = None) -> str:
    """Genera l'id llegible amb correlatiu incremental dins de cada grup."""
    if part == "comuna":
        prefix = f"PC-T{tema:02d}-"
    elif part == "especifica_general":
        prefix = f"PE-G-T{tema:02d}-"
    elif part == "examen_real":
        prefix = f"EX-{any_examen}-A1-"
    else:
        raise ValueError(f"Part desconeguda: {part}")

    ids = session.exec(select(Pregunta.id).where(Pregunta.id.like(prefix + "%"))).all()
    maxim = 0
    for pid in ids:
        sufix = pid.rsplit("-", 1)[-1]
        if sufix.isdigit():
            maxim = max(maxim, int(sufix))

    return f"{prefix}{maxim + 1:04d}"
