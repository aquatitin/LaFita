"""App d'autoria de preguntes per a tests d'oposicions (ús local, un sol usuari)."""

import io
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import Body, Depends, FastAPI, HTTPException, Query
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func
from sqlmodel import Session, col, or_, select

from .database import get_session, init_db
from .duplicats import (LLINDAR_PER_DEFECTE, busca_similars, escaneja_parells,
                        normalitza, similitud_normalitzada)
from .models import Objectiu, Pregunta, pregunta_a_dict
from .temes import PARTS, temes_de
from .validacions import genera_id, valida_pregunta

init_db()

app = FastAPI(title="Autoria de preguntes — oposicions A1")


# ---------------------------------------------------------------- temes

@app.get("/api/temes")
def llista_temes():
    return PARTS


# ---------------------------------------------------------------- llista i CRUD

def _aplica_filtres(consulta, part: Optional[str], tema: Optional[int],
                    dificultat: Optional[str], revisada: Optional[str],
                    activa: Optional[str], cerca: Optional[str],
                    origen: Optional[str] = None):
    if part:
        consulta = consulta.where(Pregunta.part == part)
    if tema is not None:
        consulta = consulta.where(Pregunta.tema == tema)
    if dificultat:
        consulta = consulta.where(Pregunta.dificultat == dificultat)
    if origen:
        consulta = consulta.where(Pregunta.origen == origen)
    if revisada in ("si", "no"):
        consulta = consulta.where(Pregunta.revisada == (revisada == "si"))
    if activa in ("si", "no"):
        consulta = consulta.where(Pregunta.activa == (activa == "si"))
    if cerca:
        patro = f"%{cerca}%"
        consulta = consulta.where(or_(
            col(Pregunta.enunciat).like(patro),
            col(Pregunta.explicacio).like(patro),
        ))
    return consulta


@app.get("/api/preguntes")
def llista_preguntes(
    part: Optional[str] = None,
    tema: Optional[int] = None,
    dificultat: Optional[str] = None,
    revisada: Optional[str] = None,
    activa: Optional[str] = None,
    cerca: Optional[str] = None,
    origen: Optional[str] = None,
    pagina: int = Query(1, ge=1),
    per_pagina: int = Query(50, ge=1, le=500),
    session: Session = Depends(get_session),
):
    total = session.exec(_aplica_filtres(
        select(func.count()).select_from(Pregunta),
        part, tema, dificultat, revisada, activa, cerca, origen,
    )).one()
    consulta = _aplica_filtres(select(Pregunta), part, tema, dificultat,
                               revisada, activa, cerca, origen)
    pagina_actual = session.exec(
        consulta.order_by(Pregunta.id)
        .offset((pagina - 1) * per_pagina)
        .limit(per_pagina)
    ).all()
    return {
        "total": total,
        "pagina": pagina,
        "per_pagina": per_pagina,
        "resultats": [pregunta_a_dict(p) for p in pagina_actual],
    }


def _assigna_camps(p: Pregunta, dades: dict) -> None:
    p.enunciat = dades["enunciat"].strip()
    p.opcio_a = dades["opcio_a"].strip()
    p.opcio_b = dades["opcio_b"].strip()
    p.opcio_c = dades["opcio_c"].strip()
    p.opcio_d = dades["opcio_d"].strip()
    p.correcta = dades["correcta"].strip().upper()
    p.explicacio = dades["explicacio"].strip()
    p.dificultat = dades["dificultat"]
    p.origen = dades.get("origen") or "propi"
    p.font = (dades.get("font") or "").strip()
    p.referencia_legal = (dades.get("referencia_legal") or "").strip() or None
    p.revisada = bool(dades.get("revisada", False))
    p.activa = bool(dades.get("activa", True))
    p.modificada_el = datetime.now()


@app.post("/api/preguntes", status_code=201)
def crea_pregunta(dades: dict = Body(...), session: Session = Depends(get_session)):
    errors = valida_pregunta(dades)
    if errors:
        raise HTTPException(status_code=422, detail=errors)

    p = Pregunta(
        id=genera_id(session, dades["part"], dades.get("tema"), dades.get("any")),
        part=dades["part"],
        tema=dades.get("tema"),
        any_examen=dades.get("any"),
        enunciat="", opcio_a="", opcio_b="", opcio_c="", opcio_d="",
        correcta="", explicacio="",
        dificultat=dades["dificultat"],
    )
    _assigna_camps(p, dades)
    p.creada_el = datetime.now()
    session.add(p)
    session.commit()
    session.refresh(p)
    return pregunta_a_dict(p)


@app.get("/api/preguntes/{pregunta_id}")
def obten_pregunta(pregunta_id: str, session: Session = Depends(get_session)):
    p = session.get(Pregunta, pregunta_id)
    if not p:
        raise HTTPException(status_code=404, detail="Pregunta no trobada.")
    return pregunta_a_dict(p)


@app.put("/api/preguntes/{pregunta_id}")
def actualitza_pregunta(pregunta_id: str, dades: dict = Body(...),
                        session: Session = Depends(get_session)):
    p = session.get(Pregunta, pregunta_id)
    if not p:
        raise HTTPException(status_code=404, detail="Pregunta no trobada.")

    # La part/tema/any es poden reassignar. Si canvien, com que determinen l'id,
    # cal regenerar l'id (amb un correlatiu nou dins del grup de destinació).
    nova_part = dades.get("part", p.part)
    nou_tema = dades.get("tema") if "tema" in dades else p.tema
    nou_any = dades.get("any") if "any" in dades else p.any_examen
    if nova_part == "examen_real":
        nou_tema = None
    else:
        nou_any = None
    dades = {**dades, "part": nova_part, "tema": nou_tema, "any": nou_any}

    errors = valida_pregunta(dades)
    if errors:
        raise HTTPException(status_code=422, detail=errors)

    canvia_grup = (nova_part != p.part or nou_tema != p.tema or nou_any != p.any_examen)
    if not canvia_grup:
        _assigna_camps(p, dades)
        session.add(p)
        session.commit()
        session.refresh(p)
        return pregunta_a_dict(p)

    # Canvi de grup: nou id, conservant la data de creació. Reemplacem la fila.
    nou = Pregunta(
        id=genera_id(session, nova_part, nou_tema, nou_any),
        part=nova_part, tema=nou_tema, any_examen=nou_any,
        enunciat="", opcio_a="", opcio_b="", opcio_c="", opcio_d="",
        correcta="", explicacio="", dificultat=dades["dificultat"],
    )
    _assigna_camps(nou, dades)
    nou.creada_el = p.creada_el
    session.delete(p)
    session.add(nou)
    session.commit()
    session.refresh(nou)
    return pregunta_a_dict(nou)


@app.post("/api/preguntes/{pregunta_id}/revisada")
def marca_revisada(pregunta_id: str, dades: dict = Body(...),
                   session: Session = Depends(get_session)):
    """Canvi ràpid de l'estat de revisió des de la llista, sense obrir el formulari."""
    p = session.get(Pregunta, pregunta_id)
    if not p:
        raise HTTPException(status_code=404, detail="Pregunta no trobada.")
    p.revisada = bool(dades.get("revisada", not p.revisada))
    p.modificada_el = datetime.now()
    session.add(p)
    session.commit()
    return {"id": p.id, "revisada": p.revisada}


@app.delete("/api/preguntes/{pregunta_id}")
def elimina_pregunta(pregunta_id: str, session: Session = Depends(get_session)):
    p = session.get(Pregunta, pregunta_id)
    if not p:
        raise HTTPException(status_code=404, detail="Pregunta no trobada.")
    session.delete(p)
    session.commit()
    return {"eliminada": pregunta_id}


# ---------------------------------------------------------------- duplicats

def _tots_els_enunciats(session: Session, exclou_id: Optional[str] = None) -> list:
    files = session.exec(select(Pregunta.id, Pregunta.enunciat)).all()
    return [(pid, enunciat) for pid, enunciat in files if pid != exclou_id]


@app.post("/api/duplicats/comprova")
def comprova_duplicats(dades: dict = Body(...), session: Session = Depends(get_session)):
    """Comprovació en temps real mentre s'escriu l'enunciat al formulari."""
    enunciat = dades.get("enunciat") or ""
    exclou_id = dades.get("exclou_id")
    llindar = float(dades.get("llindar", LLINDAR_PER_DEFECTE))
    similars = busca_similars(enunciat, _tots_els_enunciats(session, exclou_id), llindar)
    return {"similars": similars}


@app.get("/api/duplicats/escaneja")
def escaneja_duplicats(llindar: float = Query(LLINDAR_PER_DEFECTE, ge=0.5, le=1.0),
                       session: Session = Depends(get_session)):
    """Escaneja tota la base de dades i retorna parells sospitosos."""
    parells = escaneja_parells(_tots_els_enunciats(session), llindar)
    return {"llindar": llindar, "parells": parells}


# ---------------------------------------------------------------- progrés

@app.get("/api/progres")
def progres(session: Session = Depends(get_session)):
    preguntes = session.exec(select(Pregunta)).all()
    objectius = {(o.part, o.tema): o.objectiu for o in session.exec(select(Objectiu)).all()}

    resultat = {}
    for clau_part, info in PARTS.items():
        files = []
        if clau_part == "examen_real":
            # Agrupa per any en lloc de tema
            anys = sorted({p.any_examen for p in preguntes
                           if p.part == clau_part and p.any_examen})
            grups = [(a, f"Examen {a}") for a in anys]
            clau_de = lambda p: p.any_examen  # noqa: E731
        else:
            grups = [(t, titol) for t, titol in info["temes"].items()]
            clau_de = lambda p: p.tema  # noqa: E731

        for clau, titol in grups:
            del_grup = [p for p in preguntes if p.part == clau_part and clau_de(p) == clau]
            files.append({
                "tema": clau,
                "titol": titol,
                "total": len(del_grup),
                "revisades": sum(1 for p in del_grup if p.revisada),
                "actives": sum(1 for p in del_grup if p.activa),
                "objectiu": objectius.get((clau_part, clau), 0),
            })
        resultat[clau_part] = {
            "nom": info["nom"],
            "temes": files,
            "total": sum(f["total"] for f in files),
        }

    resultat["total_general"] = len(preguntes)
    resultat["total_revisades"] = sum(1 for p in preguntes if p.revisada)
    resultat["total_actives"] = sum(1 for p in preguntes if p.activa)
    return resultat


@app.put("/api/objectius")
def desa_objectiu(dades: dict = Body(...), session: Session = Depends(get_session)):
    part = dades.get("part")
    tema = dades.get("tema")
    objectiu = dades.get("objectiu")
    if part not in PARTS or not isinstance(tema, int) or not isinstance(objectiu, int) \
            or objectiu < 0:
        raise HTTPException(status_code=422, detail=["Objectiu no vàlid."])

    o = session.get(Objectiu, (part, tema))
    if o:
        o.objectiu = objectiu
    else:
        o = Objectiu(part=part, tema=tema, objectiu=objectiu)
    session.add(o)
    session.commit()
    return {"part": part, "tema": tema, "objectiu": objectiu}


# ---------------------------------------------------------------- importació

def _es_duplicat_real(session: Session, dades: dict, id_candidat: str) -> bool:
    """Dos enunciats semblants amb opcions diferents són preguntes diferents.

    Confirma el duplicat només si les opcions de resposta també s'assemblen.
    """
    candidat = session.get(Pregunta, id_candidat)
    if not candidat:
        return True
    opcions_noves = normalitza(" ".join(
        dades.get(f"opcio_{lletra}") or "" for lletra in "abcd"))
    opcions_velles = normalitza(" ".join(
        [candidat.opcio_a, candidat.opcio_b, candidat.opcio_c, candidat.opcio_d]))
    return similitud_normalitzada(opcions_noves, opcions_velles) >= 0.8


@app.post("/api/importa")
def importa(preguntes: list = Body(...), session: Session = Depends(get_session)):
    """Importa una llista de preguntes en JSON (sense id; es generen aquí)."""
    if not isinstance(preguntes, list):
        raise HTTPException(status_code=422, detail=["S'esperava una llista de preguntes."])

    existents = _tots_els_enunciats(session)
    importades, rebutjades = [], []

    for index, dades in enumerate(preguntes):
        if not isinstance(dades, dict):
            rebutjades.append({"index": index, "motius": ["No és un objecte JSON vàlid."]})
            continue

        errors = valida_pregunta(dades)
        if errors:
            rebutjades.append({"index": index, "motius": errors})
            continue

        similars = busca_similars(dades["enunciat"], existents)
        if similars and _es_duplicat_real(session, dades, similars[0]["id"]):
            motius = [f"Possible duplicat de {s['id']} (similitud {s['similitud']})"
                      for s in similars]
            rebutjades.append({"index": index, "motius": motius})
            continue

        p = Pregunta(
            id=genera_id(session, dades["part"], dades.get("tema"), dades.get("any")),
            part=dades["part"],
            tema=dades.get("tema"),
            any_examen=dades.get("any"),
            enunciat="", opcio_a="", opcio_b="", opcio_c="", opcio_d="",
            correcta="", explicacio="",
            dificultat=dades["dificultat"],
        )
        _assigna_camps(p, dades)
        session.add(p)
        session.commit()
        existents.append((p.id, p.enunciat))
        importades.append(p.id)

    return {
        "importades": len(importades),
        "ids": importades,
        "rebutjades": len(rebutjades),
        "detall_rebutjades": rebutjades,
    }


# ---------------------------------------------------------------- exportació

def _preguntes_filtrades(session, part, tema, dificultat, revisada, activa,
                         cerca, origen=None):
    consulta = _aplica_filtres(select(Pregunta), part, tema, dificultat,
                               revisada, activa, cerca, origen)
    return session.exec(consulta.order_by(Pregunta.id)).all()


@app.get("/api/exporta/json")
def exporta_json(
    part: Optional[str] = None, tema: Optional[int] = None,
    dificultat: Optional[str] = None, revisada: Optional[str] = None,
    activa: Optional[str] = None, cerca: Optional[str] = None,
    origen: Optional[str] = None,
    session: Session = Depends(get_session),
):
    preguntes = _preguntes_filtrades(session, part, tema, dificultat,
                                     revisada, activa, cerca, origen)
    contingut = json.dumps([pregunta_a_dict(p) for p in preguntes],
                           ensure_ascii=False, indent=2)
    nom = f"preguntes_{datetime.now():%Y%m%d_%H%M%S}.json"
    return Response(
        content=contingut,
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{nom}"'},
    )


def _pregunta_produccio(p: Pregunta) -> dict:
    """Format net per a la web pública: només els camps que necessita un test,
    sense metadades internes d'autoria (revisada, origen, font, dates...)."""
    return {
        "id": p.id,
        "part": p.part,
        "tema": p.tema,
        "any": p.any_examen,
        "enunciat": p.enunciat,
        "opcions": {
            "A": p.opcio_a, "B": p.opcio_b, "C": p.opcio_c, "D": p.opcio_d,
        },
        "correcta": p.correcta,
        "explicacio": p.explicacio,
        "dificultat": p.dificultat,
        "referencia_legal": p.referencia_legal,
    }


@app.get("/api/exporta/produccio")
def exporta_produccio(
    part: Optional[str] = None, tema: Optional[int] = None,
    dificultat: Optional[str] = None, origen: Optional[str] = None,
    revisada: str = "si", activa: str = "si",
    session: Session = Depends(get_session),
):
    """Exportació per posar a producció: per defecte només preguntes revisades
    i actives, en format net per a la web pública."""
    preguntes = _preguntes_filtrades(session, part, tema, dificultat,
                                     revisada, activa, None, origen)
    contingut = json.dumps([_pregunta_produccio(p) for p in preguntes],
                           ensure_ascii=False, indent=2)
    nom = f"produccio_{datetime.now():%Y%m%d_%H%M%S}.json"
    return Response(
        content=contingut,
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{nom}"'},
    )


COLUMNES_XLSX = [
    "id", "part", "tema", "any", "enunciat", "opcio_a", "opcio_b", "opcio_c",
    "opcio_d", "correcta", "explicacio", "dificultat", "origen", "font",
    "referencia_legal", "revisada", "activa", "creada_el", "modificada_el",
]


@app.get("/api/exporta/xlsx")
def exporta_xlsx(
    part: Optional[str] = None, tema: Optional[int] = None,
    dificultat: Optional[str] = None, revisada: Optional[str] = None,
    activa: Optional[str] = None, cerca: Optional[str] = None,
    origen: Optional[str] = None,
    session: Session = Depends(get_session),
):
    from openpyxl import Workbook
    from openpyxl.styles import Font
    from openpyxl.utils import get_column_letter

    preguntes = _preguntes_filtrades(session, part, tema, dificultat,
                                     revisada, activa, cerca, origen)
    llibre = Workbook()
    full = llibre.active
    full.title = "Preguntes"
    full.append(COLUMNES_XLSX)
    for cella in full[1]:
        cella.font = Font(bold=True)
    full.freeze_panes = "A2"

    amplades = {"id": 18, "enunciat": 60, "opcio_a": 35, "opcio_b": 35,
                "opcio_c": 35, "opcio_d": 35, "explicacio": 60, "font": 20,
                "referencia_legal": 20, "creada_el": 20, "modificada_el": 20}
    for index, columna in enumerate(COLUMNES_XLSX, start=1):
        full.column_dimensions[get_column_letter(index)].width = amplades.get(columna, 12)

    for p in preguntes:
        d = pregunta_a_dict(p)
        full.append([d[c] for c in COLUMNES_XLSX])

    buffer = io.BytesIO()
    llibre.save(buffer)
    nom = f"preguntes_{datetime.now():%Y%m%d_%H%M%S}.xlsx"
    return Response(
        content=buffer.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{nom}"'},
    )


# ---------------------------------------------------------------- frontend

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
